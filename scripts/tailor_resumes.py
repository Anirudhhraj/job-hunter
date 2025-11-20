"""Tailor resumes for new jobs - with scoring feedback."""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import SessionLocal, Job
from src.utils.description_fetcher import fetch_job_description
from src.utils.html_cleaner import clean_description
from src.utils.latex_utils import latex_to_text
from src.utils.resume_scorer import ResumeScorer
from src.utils.resume_tailor import tailor_latex_resume
from src.utils.logger import setup_logger
import requests

logger = setup_logger(__name__)

def send_latex_file_to_telegram(job, tailored_latex, score_info=None):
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
    
    # Build caption with score info
    caption = f"""Tailored Resume Ready!

Job: {job.title}
Company: {job.company}
Location: {job.location}
"""
    
    if score_info:
        caption += f"""
Match Score: {score_info['total']:.1f}/100
Matched Skills: {', '.join(score_info['matched_skills'][:5])}
"""
        if score_info['missing_skills']:
            caption += f"Missing: {', '.join(score_info['missing_skills'][:3])}\n"
    
    caption += """
Steps:
1. Download .tex file
2. Compile in Overleaf
3. Apply immediately!"""
    
    # Send file
    url = f"https://api.telegram.org/bot{bot_token}/sendDocument"
    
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
        if temp_path.exists():
            temp_path.unlink()

def main():
    """Main entry point."""
    
    logger.info("Starting resume tailoring workflow...")
    
    # Read job IDs from file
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
        logger.info("No job IDs - nothing to tailor")
        print("No new jobs - exiting")
        return
    
    job_ids = [int(id.strip()) for id in content.split(',') if id.strip()]
    
    if not job_ids:
        logger.info("Empty job IDs list")
        print("No jobs to tailor")
        return
    
    logger.info(f"Found {len(job_ids)} jobs to tailor")
    
    # Check API key
    if not os.environ.get("GOOGLE_API_KEY"):
        logger.error("GOOGLE_API_KEY not set")
        print("ERROR: GOOGLE_API_KEY not configured")
        sys.exit(1)
    
    # Initialize scorer
    scorer = ResumeScorer()
    
    # Load resume
    from src.utils.resume_tailor import load_latex_resume
    latex_resume = load_latex_resume()
    
    if not latex_resume:
        logger.error("Could not load resume.tex")
        print("ERROR: resume.tex not found")
        sys.exit(1)
    
    plain_resume = latex_to_text(latex_resume)
    
    # Process jobs
    db = SessionLocal()
    
    try:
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
            raw_desc = fetch_job_description(job)
            
            if not raw_desc or len(raw_desc) < 100:
                logger.warning(f"No description for {job.title} @ {job.company}")
                print(f"     Skipped - no description")
                skipped_count += 1
                continue
            
            # Clean description
            cleaned_desc = clean_description(raw_desc)
            
            logger.info(f"Fetched description ({len(cleaned_desc)} chars)")
            print(f"    Description: {len(cleaned_desc)} chars")
            
            # Score baseline
            baseline_score = scorer.score(plain_resume, cleaned_desc)
            
            print(f"      Baseline score: {baseline_score['total']:.1f}/100")
            print(f"      Missing skills: {', '.join(baseline_score['missing_skills'][:3])}")
            
            # Tailor with feedback
            tailored_latex = tailor_latex_resume(
                job.title,
                job.company,
                cleaned_desc,
                baseline_score['missing_skills']
            )
            
            if not tailored_latex:
                logger.error(f"Failed to tailor for {job.title}")
                print(f"    ✗ Tailoring failed")
                skipped_count += 1
                continue
            
            # Score tailored version
            tailored_plain = latex_to_text(tailored_latex)
            tailored_score = scorer.score(tailored_plain, cleaned_desc)
            
            improvement = tailored_score['total'] - baseline_score['total']
            
            logger.info(f"Tailored score: {tailored_score['total']:.1f} ({improvement:+.1f})")
            print(f"     Tailored score: {tailored_score['total']:.1f} ({improvement:+.1f})")
            
            # Send to Telegram
            send_latex_file_to_telegram(job, tailored_latex, tailored_score)
            print(f"     Sent to Telegram")
            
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
