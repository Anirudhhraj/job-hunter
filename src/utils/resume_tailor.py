"""Resume tailoring with Gemini - Fully context-aware, zero hardcoding."""
import os
from pathlib import Path
import google.generativeai as genai
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

GENERATION_CONFIG = {
    "temperature": 0.25,
    "top_p": 0.9,
    "top_k": 50,
    "max_output_tokens": 8192,
    "candidate_count": 1
}

SAFETY_SETTINGS = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]

def load_latex_resume():
    """Load LaTeX resume template."""
    resume_path = Path(__file__).parent.parent.parent / "data" / "resume.tex"
    
    if not resume_path.exists():
        logger.error("resume.tex not found in data/ folder")
        return None
    
    with open(resume_path, 'r', encoding='utf-8') as f:
        return f.read()

def create_prompt(job_title, company, description, latex_resume, missing_skills=None):
    """
    Ultra-minimal prompt that trusts Gemini's intelligence.
    
    Key insight: Gemini already knows what keywords matter for each role.
    We just need to tell it: analyze the job, enhance the resume, preserve structure.
    """
    
    # Optional: pass missing_skills from scorer if available
    missing_section = ""
    if missing_skills and len(missing_skills) > 0:
        missing_section = f"\nMISSING SKILLS FROM RESUME: {', '.join(missing_skills[:8])}"
    
    return f"""You are an expert ATS resume optimizer. Analyze this job and enhance the resume with relevant keywords and modify to add technicality whevever necessary. You are alwasy at all times guided by the job description provided and the project material provided in the resume latex code.
    You are never under any circumstance allowed to remove technical details and add generic soundin buzzwords, go over the resume section by section and analyse each project in its entirety and while maintaining all of it technical implementation points and quantifiable details, you can add whatever else 
    that you think works better for the given job description for my projects.

JOB: {job_title} at {company}

JOB DESCRIPTION:
{description}
{missing_section}

CURRENT RESUME:
{latex_resume}

INSTRUCTIONS:
1. Analyze the job requirements and identify critical technical skills, tools, and methodologies
2. Find places in the resume where these skills/tools are implicitly used but not explicitly named
3. Add relevant keywords naturally by:
   - Expanding abbreviations (API → RESTful API)
   - Adding industry terms (code → production-grade code)
   - Specifying tools/frameworks used (analysis → statistical analysis)
   - Adding process context (deployment → CI/CD deployment)

PRESERVE (never change):
- ALL LaTeX commands and structure
- ALL numbers: 78, 90%, 5000, 85%, 72%, 91%, 2.17, 62%, 15%
- ALL technical terms: AWS, Terraform, TensorFlow, BPTT, DynamoDB, etc. not limited to these but whatever you think might be good for the ats considering the job description provided 

ENHANCE (add keywords naturally):
- Make implicit skills explicit
- Add standard methodologies that apply to the work
- Use job's terminology where truthful
- Add descriptive qualifiers that fit
- You are never to remove quantifiable metrics that already exist, always see how you can better the existing point for ats while keeping the quantifiers intact
- Think like a recruiter hiring for this role and make those changes you think will help parse the ats system for the role provided

EXAMPLES:
"Built system" → "Built distributed system with microservices architecture"
"Analyzed data" → "Performed statistical analysis using Python and Pandas"
"API" → "RESTful API with automated testing"

Return ONLY the complete LaTeX code, no markdown, no explanation."""

def tailor_latex_resume(job_title, company, description, missing_skills=None):
    """
    Context-aware resume tailoring - lets Gemini do the intelligent work.
    
    No hardcoded keywords, no role detection logic.
    Gemini analyzes the job description and knows what to emphasize.
    """
    
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GOOGLE_API_KEY not set")
        return None
    
    latex_resume = load_latex_resume()
    if not latex_resume:
        return None
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        model_name='gemini-2.5-pro',
        generation_config=GENERATION_CONFIG,
        safety_settings=SAFETY_SETTINGS
    )
    
    prompt = create_prompt(job_title, company, description, latex_resume, missing_skills)
    
    try:
        logger.info(f"Tailoring resume for {job_title} at {company}")
        response = model.generate_content(prompt)
        tailored = response.text.strip()
        
        # Clean markdown artifacts
        if tailored.startswith('```'):
            lines = tailored.split('\n')
            if lines[0].startswith('```'): lines = lines[1:]
            if lines and lines[-1].startswith('```'): lines = lines[:-1]
            tailored = '\n'.join(lines).strip()
        
        if tailored.startswith(('latex\n', 'tex\n')):
            tailored = '\n'.join(tailored.split('\n')[1:]).strip()
        
        if not tailored or len(tailored) < 100:
            logger.error("Empty or short response")
            return None
        
        # Find LaTeX start if needed
        if not tailored.lstrip().startswith('\\'):
            for i, line in enumerate(tailored.split('\n')):
                if line.strip().startswith('\\'):
                    tailored = '\n'.join(tailored.split('\n')[i:])
                    break
        
        logger.info("Resume tailored successfully")
        return tailored
        
    except Exception as e:
        logger.error(f"Tailoring error: {e}")
        return None

def validate_latex_structure(latex_code):
    """Quick validation."""
    if not latex_code:
        return False, "Empty code"
    
    begins = []
    ends = []
    
    for line in latex_code.split('\n'):
        if '\\begin{' in line:
            start = line.find('\\begin{') + 7
            end = line.find('}', start)
            if end > start:
                begins.append(line[start:end])
        
        if '\\end{' in line:
            start = line.find('\\end{') + 5
            end = line.find('}', start)
            if end > start:
                ends.append(line[start:end])
    
    if begins != ends:
        return False, f"Mismatched: {begins} vs {ends}"
    
    essentials = ['\\documentclass', '\\begin{document}', '\\end{document}']
    for req in essentials:
        if req not in latex_code:
            return False, f"Missing {req}"
    
    return True, "Valid"