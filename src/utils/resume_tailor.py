"""Resume tailoring with Gemini."""
import os
from pathlib import Path
import google.generativeai as genai
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def load_latex_resume():
    """Load LaTeX resume template."""
    resume_path = Path(__file__).parent.parent.parent / "data" / "resume.tex"
    
    if not resume_path.exists():
        logger.error("resume.tex not found in data/ folder")
        return None
    
    with open(resume_path, 'r', encoding='utf-8') as f:
        return f.read()

def create_tailoring_prompt(job_title, company, description, latex_resume, missing_skills=None):
    """Create optimized tailoring prompt with feedback."""
    
    skill_guidance = ""
    if missing_skills:
        skill_guidance = f"""
PRIORITY SKILLS TO EMPHASIZE:
The job requires these skills - find where you've used them and make it explicit:
{chr(10).join(f"- {skill}: Look for related experience in your projects" for skill in missing_skills[:5])}
"""
    
    return f"""You are an expert ATS resume optimizer. Tailor this LaTeX resume for the job.

JOB: {job_title} at {company}

JOB REQUIREMENTS:
{description[:2500]}

{skill_guidance}

CRITICAL RULES:
1. PRESERVE ALL LaTeX formatting (\\commands, \\begin, \\end, structure)
2. NEVER remove numbers, percentages, or metrics (91%, 100K, 78 resources, etc.)
3. NEVER remove technical terms (TensorFlow, Terraform, BPTT, etc.)
4. ONLY modify text content to integrate job keywords naturally
5. Keep bullet points concise and impactful
6. Stay 100% truthful - never fabricate experience

OPTIMIZATION EXAMPLES:
If job needs "data pipeline" and you have "automated reporting":
  BEFORE: "Built automated reporting system using Python"
  AFTER: "Built automated data pipeline for reporting using Python, processing 100K+ records"
  (Added keyword + kept metric + stayed truthful)

If job needs "ETL" and you have data processing:
  BEFORE: "Processed customer data for analysis"
  AFTER: "Developed ETL workflows to process customer data for analysis"
  (Added ETL terminology naturally)

CURRENT LATEX RESUME:
{latex_resume}

Return ONLY the complete modified LaTeX code with no preamble or explanation:"""

def tailor_latex_resume(job_title, company, description, missing_skills=None):
    """
    Tailor LaTeX resume using Gemini.
    
    Args:
        job_title: Job title
        company: Company name
        description: Clean job description
        missing_skills: List of skills to emphasize (optional)
        
    Returns:
        Tailored LaTeX code or None if failed
    """
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GOOGLE_API_KEY not set")
        return None
    
    latex_resume = load_latex_resume()
    if not latex_resume:
        return None
    
    # Configure Gemini
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    # Create prompt
    prompt = create_tailoring_prompt(
        job_title, 
        company, 
        description, 
        latex_resume,
        missing_skills
    )
    
    try:
        response = model.generate_content(prompt)
        tailored = response.text.strip()
        
        # Remove markdown code blocks if present
        if tailored.startswith('```'):
            lines = tailored.split('\n')
            tailored = '\n'.join(lines[1:-1]) if '```' in lines[-1] else '\n'.join(lines[1:])
        
        return tailored
        
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return None