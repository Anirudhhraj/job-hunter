"""Tailor resumes for new jobs - runs after main scraper."""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import SessionLocal
from src.database.crud import get_new_jobs_since
from src.utils.description_fetcher import fetch_job_description
from src.utils.logger import setup_logger
import google.generativeai as genai
import requests


logger = setup_logger(__name__)


def load_latex_resume():
    """Load LaTeX resume template."""
    resume_path = Path(__file__).parent.parent / "data" / "resume.tex"
    
    if not resume_path.exists():
        logger.error("resume.tex not found in data/ folder")
        return None
    
    with open(resume_path, 'r', encoding='utf-8') as f:
        return f.read()


def tailor_latex_resume(job_title, company, description, latex_resume):
    """Tailor LaTeX resume using Google Gemini."""
    
    # Configure Gemini
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GOOGLE_API_KEY not set")
        return None
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""Tailor this LaTeX resume for the job. Preserve ALL formatting commands.

CRITICAL RULES:
1. Keep ALL \\commands, \\begin, \\end, structure EXACTLY as is
2. ONLY modify text content inside sections
3. NEVER fabricate skills or experience
4. Use job description keywords naturally in existing bullet points
5. Keep bullet points concise and impactful
6. Return COMPLETE LaTeX code ready to compile
7. Do NOT add any explanations or markdown - ONLY the LaTeX code

Job: {job_title} at {company}

Job Description:
{description[:3000]}

Current LaTeX Resume:
{latex_resume}

Return ONLY the modified LaTeX code with no preamble or explanation:"""
    
    try:
        response = model.generate_content(prompt)
        
        # Extract text from response
        tailored = response.text.strip()
        
        # Remove markdown code blocks if Gemini added them
        if tailored.startswith('```'):
            # Remove first line (```latex or ```)
            lines = tailored.split('\n')
            tailored = '\n'.join(lines[1:-1]) if lines[-1].strip() == '```' else '\n'.join(lines[1:])
        
        return tailored
        
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return None

def send_latex_file_to_telegram(job, tailored_latex):
    """Send tailored LaTeX file via Telegram."""
    
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        logger.error("Telegram credentials not configured")
        return
    
    # Create filename
    safe_title = "".join(c for c in job.title if c.isalnum() or c in (' ', '-')).strip()
    safe_title = safe_title.replace(' ', '_')[:50]
    filename = f"Resume_{job.company}_{safe_title}.tex"
    
    # Save to temp file
    temp_path = Path(filename)
    with open(temp_path, 'w', encoding='utf-8') as f:
        f.write(tailored_latex)
    
    # Send file
    url = f"https://api.telegram.org/bot{bot_token}/sendDocument"
    
    caption = f"""Tailored Resume Ready!

Job: {job.title}
Company: {job.company}
Location: {job.location}

Steps:
1. Download .tex file
2. Open in Overleaf/TeXstudio
3. Compile to PDF
4. Apply immediately!"""
    
    try:
        with open(temp_path, 'rb') as f:
            files = {'document': f}
            data = {'chat_id': chat_id, 'caption': caption}
            response = requests.post(url, files=files, data=data)
            response.raise_for_status()
            
        logger.info(f"Sent tailored resume for {job.title} @ {job.company}")
        
    except Exception as e:
        logger.error(f"Failed to send Telegram file: {e}")
    
    finally:
        # Cleanup temp file
        if temp_path.exists():
            temp_path.unlink()


def main():
    """Main entry point - tailor resumes for specific jobs."""
    
    logger.info("Starting resume tailoring workflow...")
    
    # NEW: Read job IDs from file
    if len(sys.argv) < 2:
        logger.error("No job IDs file provided")
        print("ERROR: Usage: python tailor_resumes.py <job_ids_file>")
        sys.exit(1)
    
    job_ids_file = sys.argv[1]
    
    if not Path(job_ids_file).exists():
        logger.error(f"Job IDs file not found: {job_ids_file}")
        print(f"ERROR: {job_ids_file} not found")
        sys.exit(1)
    
    # Read job IDs
    with open(job_ids_file, 'r') as f:
        content = f.read().strip()
    
    if not content:
        logger.info("No job IDs in file - nothing to tailor")
        print("No new jobs - exiting")
        return
    
    job_ids = [int(id.strip()) for id in content.split(',') if id.strip()]
    
    if not job_ids:
        logger.info("Empty job IDs list")
        print("No jobs to tailor")
        return
    
    logger.info(f"Found {len(job_ids)} jobs to tailor: {job_ids}")
    
    # Check for API key
    if not os.environ.get("GOOGLE_API_KEY"):
        logger.error("GOOGLE_API_KEY not set")
        print("ERROR: GOOGLE_API_KEY not configured")
        sys.exit(1)
    
    # Load resume
    latex_resume = load_latex_resume()
    
    if not latex_resume:
        logger.error("Could not load resume.tex")
        print("ERROR: resume.tex not found")
        sys.exit(1)
    
    # Get specific jobs by ID
    db = SessionLocal()
    
    try:
        from src.database.models import Job
        
        jobs = db.query(Job).filter(Job.id.in_(job_ids)).all()
        
        if not jobs:
            logger.warning(f"No jobs found for IDs: {job_ids}")
            print("No matching jobs in database")
            return
        
        logger.info(f"Processing {len(jobs)} jobs")
        print(f"\nTailoring resumes for {len(jobs)} jobs...")
        
        tailored_count = 0
        skipped_count = 0
        
        for job in jobs:
            print(f"\n  Processing: {job.title} @ {job.company}")
            
            # Fetch description
            description = fetch_job_description(job)
            
            if not description or len(description) < 100:
                logger.warning(f"No description for {job.title} @ {job.company}")
                print(f"    ⚠ Skipped - no description available")
                skipped_count += 1
                continue
            
            logger.info(f"Fetched description ({len(description)} chars)")
            print(f"    ✓ Fetched description ({len(description)} chars)")
            
            # Tailor resume
            tailored_latex = tailor_latex_resume(
                job.title,
                job.company,
                description,
                latex_resume
            )
            
            if not tailored_latex:
                logger.error(f"Failed to tailor for {job.title}")
                print(f"    ✗ Tailoring failed")
                skipped_count += 1
                continue
            
            logger.info("Resume tailored successfully")
            print(f"    ✓ Resume tailored")
            
            # Send to Telegram
            send_latex_file_to_telegram(job, tailored_latex)
            print(f"    ✓ Sent to Telegram")
            
            tailored_count += 1
        
        print(f"\n{'='*60}")
        print(f"TAILORING COMPLETE")
        print(f"{'='*60}")
        print(f"Tailored: {tailored_count}")
        print(f"Skipped: {skipped_count}")
        print(f"{'='*60}")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()