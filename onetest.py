"""Test resume tailoring locally with jobs from last 3 days."""
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import SessionLocal, Job
from src.database.crud import get_new_jobs_since
from datetime import datetime, timedelta

def main():
    """Create job IDs file from last 3 days for testing."""
    
    print("=" * 60)
    print("LOCAL TESTING: RESUME TAILORING")
    print("=" * 60)
    
    # Get jobs from last 3 days
    db = SessionLocal()
    
    try:
        print("\nFetching jobs from last 3 days...")
        
        # Calculate 3 days ago
        cutoff = datetime.utcnow() - timedelta(days=3)
        
        jobs = db.query(Job).filter(Job.first_seen >= cutoff).all()
        
        if not jobs:
            print("No jobs found in last 3 days")
            print("\nRun the scraper first to get some jobs:")
            print("  python scripts/run_scraper.py")
            return
        
        print(f"Found {len(jobs)} jobs from last 3 days\n")
        
        # Show first 5
        print("Sample jobs:")
        for idx, job in enumerate(jobs[:5], 1):
            print(f"  {idx}. {job.title} @ {job.company}")
        
        if len(jobs) > 5:
            print(f"  ... and {len(jobs) - 5} more")
        
        # Create job IDs file
        job_ids = [str(job.id) for job in jobs]
        
        test_file = Path("test_job_ids.txt")
        with open(test_file, 'w') as f:
            f.write(','.join(job_ids))
        
        print(f"\nCreated test file: {test_file}")
        print(f"Contains {len(job_ids)} job IDs")
        
        # Check for resume
        resume_path = Path("data/resume.tex")
        if not resume_path.exists():
            print("\n⚠ WARNING: data/resume.tex not found!")
            print("Create your LaTeX resume at data/resume.tex before running tailoring")
            return
        
        print("\n✓ Resume file found")
        
        # Check for API key
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("\n⚠ WARNING: ANTHROPIC_API_KEY not set!")
            print("Set it with: $env:ANTHROPIC_API_KEY='your-key'")
            return
        
        print("✓ API key configured")
        
        # Ready to test
        print("\n" + "=" * 60)
        print("READY TO TEST")
        print("=" * 60)
        print("\nRun the tailoring script:")
        print(f"  python scripts/tailor_resumes.py test_job_ids.txt")
        print("\nThis will:")
        print(f"  1. Process {len(jobs)} jobs")
        print("  2. Fetch descriptions from APIs")
        print("  3. Tailor your resume for each")
        print("  4. Send .tex files to Telegram")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()