"""Test if feedback-driven prompts improve Gemini output."""
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.database.models import SessionLocal, Job
from src.utils.description_fetcher import fetch_job_description
from bs4 import BeautifulSoup
import html
import re
import google.generativeai as genai

# Copy all the scoring functions from previous test
def clean_description(raw):
    decoded = html.unescape(raw)
    soup = BeautifulSoup(decoded, 'html.parser')
    for el in soup(['script', 'style']):
        el.decompose()
    return ' '.join(soup.get_text().split())

def latex_to_text(latex):
    text = re.sub(r'\\[a-zA-Z]+(\{[^}]*\}|\[[^\]]*\])*', ' ', latex)
    text = re.sub(r'[{}\\%$#&_^~]', ' ', text)
    return ' '.join(text.split())

def get_skill_database_with_synonyms():
    return {
        'python': ['python', 'python3', 'py', 'pandas', 'numpy'],
        'sql': ['sql', 'mysql', 'postgresql', 'postgres'],
        'ml': ['machine learning', 'ml', 'deep learning', 'tensorflow', 'pytorch'],
        'data_pipeline': ['data pipeline', 'etl', 'data engineering'],
        'cloud': ['aws', 'azure', 'gcp', 'cloud'],
        'spark': ['spark', 'pyspark'],
        'airflow': ['airflow', 'workflow orchestration'],
        'dbt': ['dbt', 'data build tool'],
        'tableau': ['tableau', 'visualization'],
        'api': ['api', 'rest api', 'restful'],
        'terraform': ['terraform', 'iac'],
        'docker': ['docker', 'container'],
    }

def extract_skills_with_synonyms(text):
    skill_db = get_skill_database_with_synonyms()
    text_lower = text.lower()
    found = set()
    
    for family, variations in skill_db.items():
        for var in variations:
            if var in text_lower:
                found.add(family)
                break
    
    return list(found)

def score_skill_match(resume, job_desc):
    resume_skills = set(extract_skills_with_synonyms(resume))
    job_skills = set(extract_skills_with_synonyms(job_desc))
    
    if not job_skills:
        return 50, [], []
    
    matched = resume_skills & job_skills
    missing = job_skills - resume_skills
    
    overlap = len(matched) / len(job_skills) * 100
    
    return round(overlap, 2), list(matched), list(missing)

def score_bert_semantic(resume, job_desc, model):
    try:
        resume_emb = model.encode(resume[:2000])
        job_emb = model.encode(job_desc[:2000])
        similarity = cosine_similarity([resume_emb], [job_emb])[0][0]
        return round(similarity * 100, 2)
    except:
        return 0

def score_tfidf(resume, job_desc):
    try:
        vectorizer = TfidfVectorizer(max_features=500, stop_words='english', ngram_range=(1, 2))
        vectors = vectorizer.fit_transform([resume, job_desc])
        similarity = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
        return round(similarity * 100, 2)
    except:
        return 0

def final_score(resume, job_desc, bert_model):
    """Quick scoring."""
    tfidf = score_tfidf(resume, job_desc)
    bert = score_bert_semantic(resume, job_desc, bert_model)
    skills, matched, missing = score_skill_match(resume, job_desc)
    
    total = bert * 0.35 + skills * 0.30 + tfidf * 0.20 + 50 * 0.15  # Assume metrics/exp = 50
    
    return round(total, 2), matched, missing

# ============================================================
# PROMPT TESTING
# ============================================================

def create_basic_prompt(job_title, company, description, latex_resume):
    """Basic prompt (what we have now)."""
    return f"""Tailor this LaTeX resume for the job. Preserve ALL formatting.

Job: {job_title} at {company}

Job Description:
{description[:2000]}

Resume:
{latex_resume}

Return ONLY the LaTeX code:"""

def create_feedback_driven_prompt(job_title, company, description, latex_resume, missing_skills):
    """Enhanced prompt with specific feedback."""
    
    skill_instructions = ""
    if missing_skills:
        skill_instructions = f"""
CRITICAL: This job requires these skills that need emphasis:
{chr(10).join(f"- {skill}: Find where you've used this and make it explicit" for skill in missing_skills[:5])}
"""
    
    return f"""You are an expert resume tailor. Modify this LaTeX resume to match the job requirements.

JOB: {job_title} at {company}

KEY JOB REQUIREMENTS:
{description[:2000]}

{skill_instructions}

OPTIMIZATION STRATEGY:
1. Find existing bullet points that demonstrate the missing skills
2. Rephrase them to use job's exact terminology
3. Add specific keywords: {', '.join(missing_skills[:8]) if missing_skills else 'N/A'}
4. Keep ALL numbers, percentages, and metrics EXACTLY as they are
5. Preserve ALL LaTeX formatting commands

EXAMPLES:
If job needs "data pipeline" and you have "automated reporting":
  BEFORE: "Built automated reporting system"
  AFTER: "Built automated data pipeline for reporting, processing 100K+ records"

If job needs "ETL" and you have general data work:
  BEFORE: "Processed data using Python"
  AFTER: "Developed ETL workflows using Python for data transformation and loading"

CURRENT RESUME:
{latex_resume}

CRITICAL: Return ONLY the complete modified LaTeX code, no explanations:"""

def test_prompt_comparison():
    """Compare basic vs feedback-driven prompts."""
    
    print("=" * 70)
    print("PROMPT COMPARISON TEST")
    print("=" * 70)
    
    # Setup
    genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))
    gemini = genai.GenerativeModel('gemini-2.5-flash')
    bert_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    resume_path = Path("data/resume.tex")
    with open(resume_path, 'r') as f:
        latex_resume = f.read()
    
    plain_resume = latex_to_text(latex_resume)
    
    # Get best scoring job
    db = SessionLocal()
    
    try:
        jobs = db.query(Job).filter(Job.title.ilike('%data%')).limit(10).all()
        
        # Find job with most matched skills
        best_job = None
        best_matched_count = 0
        
        for job in jobs:
            raw_desc = fetch_job_description(job)
            if not raw_desc:
                continue
            
            cleaned = clean_description(raw_desc)
            _, matched, _ = score_skill_match(plain_resume, cleaned)
            
            if len(matched) > best_matched_count:
                best_matched_count = len(matched)
                best_job = job
                best_desc = cleaned
        
        if not best_job:
            print("✗ No suitable jobs for testing")
            return
        
        print(f"\nTesting on: {best_job.title} @ {best_job.company}")
        
        # Get baseline score
        baseline_score, matched, missing = final_score(plain_resume, best_desc, bert_model)
        
        print(f"\nBaseline (original resume):")
        print(f"  Score: {baseline_score:.1f}/100")
        print(f"  Matched: {matched}")
        print(f"  Missing: {missing}")
        
        # TEST 1: Basic prompt
        print("\n" + "=" * 70)
        print("TEST 1: BASIC PROMPT")
        print("=" * 70)
        
        basic_prompt = create_basic_prompt(best_job.title, best_job.company, best_desc, latex_resume)
        
        print("\nCalling Gemini...")
        response1 = gemini.generate_content(basic_prompt)
        tailored1 = response1.text.strip()
        
        # Remove markdown if present
        if tailored1.startswith('```'):
            lines = tailored1.split('\n')
            tailored1 = '\n'.join(lines[1:-1]) if '```' in lines[-1] else '\n'.join(lines[1:])
        
        plain1 = latex_to_text(tailored1)
        score1, matched1, missing1 = final_score(plain1, best_desc, bert_model)
        
        print(f"\nBasic prompt result:")
        print(f"  Score: {score1:.1f}/100 ({score1 - baseline_score:+.1f})")
        print(f"  Matched: {matched1}")
        print(f"  Missing: {missing1}")
        
        # TEST 2: Feedback-driven prompt
        print("\n" + "=" * 70)
        print("TEST 2: FEEDBACK-DRIVEN PROMPT")
        print("=" * 70)
        
        feedback_prompt = create_feedback_driven_prompt(
            best_job.title, 
            best_job.company, 
            best_desc, 
            latex_resume, 
            missing
        )
        
        print("\nCalling Gemini with targeted feedback...")
        response2 = gemini.generate_content(feedback_prompt)
        tailored2 = response2.text.strip()
        
        if tailored2.startswith('```'):
            lines = tailored2.split('\n')
            tailored2 = '\n'.join(lines[1:-1]) if '```' in lines[-1] else '\n'.join(lines[1:])
        
        plain2 = latex_to_text(tailored2)
        score2, matched2, missing2 = final_score(plain2, best_desc, bert_model)
        
        print(f"\nFeedback prompt result:")
        print(f"  Score: {score2:.1f}/100 ({score2 - baseline_score:+.1f})")
        print(f"  Matched: {matched2}")
        print(f"  Missing: {missing2}")
        
        # Comparison
        print("\n" + "=" * 70)
        print("COMPARISON")
        print("=" * 70)
        
        print(f"\nOriginal resume:       {baseline_score:.1f}/100")
        print(f"Basic prompt:          {score1:.1f}/100 ({score1 - baseline_score:+.1f})")
        print(f"Feedback prompt:       {score2:.1f}/100 ({score2 - baseline_score:+.1f})")
        
        improvement = score2 - score1
        
        print(f"\nFeedback prompt advantage: {improvement:+.1f} points")
        
        if improvement > 5:
            print("\n✓ FEEDBACK PROMPTS SIGNIFICANTLY BETTER")
            print("✓ Use feedback-driven approach in production")
            return True
        elif improvement > 0:
            print("\n✓ Feedback prompts slightly better")
            return True
        else:
            print("\n⚠ Feedback prompts no better than basic")
            return False
        
    finally:
        db.close()

"""Test prompt stability - run each 3 times."""
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# ... (copy all imports and functions from previous test) ...

def test_prompt_stability():
    """Run each prompt type 3 times, check consistency."""
    
    print("=" * 70)
    print("PROMPT STABILITY TEST (3 runs each)")
    print("=" * 70)
    
    genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))
    gemini = genai.GenerativeModel('gemini-2.5-flash')
    bert_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    resume_path = Path("data/resume.tex")
    with open(resume_path, 'r') as f:
        latex_resume = f.read()
    
    plain_resume = latex_to_text(latex_resume)
    
    # Get Aurora job (best match)
    db = SessionLocal()
    
    try:
        job = db.query(Job).filter(
            Job.company == 'aurorainnovation'
        ).first()
        
        if not job:
            print("✗ Aurora job not found")
            return
        
        raw_desc = fetch_job_description(job)
        cleaned_desc = clean_description(raw_desc)
        
        _, matched_baseline, missing_baseline = score_skill_match(plain_resume, cleaned_desc)
        
        print(f"\nJob: {job.title} @ {job.company}")
        print(f"Missing skills: {missing_baseline}")
        
        # Test basic prompt 3 times
        print("\n" + "=" * 70)
        print("BASIC PROMPT (3 runs)")
        print("=" * 70)
        
        basic_scores = []
        
        for run in range(1, 4):
            print(f"\nRun {run}:")
            
            basic_prompt = create_basic_prompt(job.title, job.company, cleaned_desc, latex_resume)
            response = gemini.generate_content(basic_prompt)
            tailored = response.text.strip()
            
            if tailored.startswith('```'):
                lines = tailored.split('\n')
                tailored = '\n'.join(lines[1:-1]) if '```' in lines[-1] else '\n'.join(lines[1:])
            
            plain = latex_to_text(tailored)
            score, matched, missing = final_score(plain, cleaned_desc, bert_model)
            
            basic_scores.append(score)
            
            print(f"  Score: {score:.1f}/100")
            print(f"  Matched: {matched}")
            print(f"  Missing: {missing}")
        
        # Test feedback prompt 3 times
        print("\n" + "=" * 70)
        print("FEEDBACK-DRIVEN PROMPT (3 runs)")
        print("=" * 70)
        
        feedback_scores = []
        
        for run in range(1, 4):
            print(f"\nRun {run}:")
            
            feedback_prompt = create_feedback_driven_prompt(
                job.title, job.company, cleaned_desc, latex_resume, missing_baseline
            )
            response = gemini.generate_content(feedback_prompt)
            tailored = response.text.strip()
            
            if tailored.startswith('```'):
                lines = tailored.split('\n')
                tailored = '\n'.join(lines[1:-1]) if '```' in lines[-1] else '\n'.join(lines[1:])
            
            plain = latex_to_text(tailored)
            score, matched, missing = final_score(plain, cleaned_desc, bert_model)
            
            feedback_scores.append(score)
            
            print(f"  Score: {score:.1f}/100")
            print(f"  Matched: {matched}")
            print(f"  Missing: {missing}")
        
        # Analysis
        print("\n" + "=" * 70)
        print("STABILITY ANALYSIS")
        print("=" * 70)
        
        basic_avg = sum(basic_scores) / len(basic_scores)
        basic_std = (sum((s - basic_avg)**2 for s in basic_scores) / len(basic_scores)) ** 0.5
        
        feedback_avg = sum(feedback_scores) / len(feedback_scores)
        feedback_std = (sum((s - feedback_avg)**2 for s in feedback_scores) / len(feedback_scores)) ** 0.5
        
        print(f"\nBasic prompt:")
        print(f"  Average: {basic_avg:.1f}/100")
        print(f"  Std dev: {basic_std:.1f}")
        print(f"  Range: {min(basic_scores):.1f} - {max(basic_scores):.1f}")
        
        print(f"\nFeedback prompt:")
        print(f"  Average: {feedback_avg:.1f}/100")
        print(f"  Std dev: {feedback_std:.1f}")
        print(f"  Range: {min(feedback_scores):.1f} - {max(feedback_scores):.1f}")
        
        print("\n" + "=" * 70)
        print("CONCLUSION:")
        print("=" * 70)
        
        if feedback_avg > basic_avg + 3:
            print(f"\n✓ FEEDBACK PROMPTS ARE BETTER (+ {feedback_avg - basic_avg:.1f} points)")
            print("✓ Use feedback-driven approach")
        elif basic_avg > feedback_avg + 3:
            print(f"\n⚠ BASIC PROMPTS ARE BETTER (+ {basic_avg - feedback_avg:.1f} points)")
            print("⚠ Feedback may be confusing Gemini")
            print("⚠ Use basic prompt instead")
        else:
            print(f"\n≈ BOTH PROMPTS SIMILAR ({abs(feedback_avg - basic_avg):.1f} point difference)")
            print("≈ Gemini output has high variance")
            print("≈ Consider using temperature=0 fo" \
            "r consistency")
        
    finally:
        db.close()

# Copy the prompt functions from previous test here
def create_basic_prompt(job_title, company, description, latex_resume):
    return f"""Tailor this LaTeX resume for the job. Preserve ALL formatting.

Job: {job_title} at {company}

Job Description:
{description[:2000]}

Resume:
{latex_resume}

Return ONLY the LaTeX code:"""

def create_feedback_driven_prompt(job_title, company, description, latex_resume, missing_skills):
    skill_instructions = ""
    if missing_skills:
        skill_instructions = f"""
CRITICAL: Add these missing skills naturally:
{', '.join(missing_skills[:5])}
"""
    
    return f"""Tailor this LaTeX resume for maximum ATS score.

Job: {job_title} at {company}

Requirements:
{description[:2000]}

{skill_instructions}

Rules:
1. Keep ALL \\commands and formatting
2. Add missing keywords naturally
3. Never remove numbers/metrics
4. Return ONLY LaTeX code

Resume:
{latex_resume}

Modified LaTeX:"""

if __name__ == "__main__":
    test_prompt_stability()