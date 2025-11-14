"""Main script to run the job scraper."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import get_companies_by_ats
from src.scrapers.greenhouse import GreenhouseScraper
from src.database.models import SessionLocal
from src.database.crud import upsert_job, get_new_jobs_since
from src.config.job_filter import job_filter
from src.utils.logger import setup_logger
from src.utils.time_utils import is_recent_job
from src.config.settings import settings
from src.notifications.telegram_notifier import send_telegram_notification


logger = setup_logger(__name__)


def scrape_all_companies():
    """Scrape jobs from all configured companies and store in database."""
    logger.info("Starting job scraper with filtering enabled...")
    
    db = SessionLocal()
    new_jobs_count = 0
    updated_jobs_count = 0
    filtered_out_count = 0
    
    try:
        greenhouse_companies = get_companies_by_ats('greenhouse')
        logger.info(f"Found {len(greenhouse_companies)} Greenhouse companies to scrape")
        
        for company in greenhouse_companies:
            company_name = company['name']
            identifier = company['identifier']
            
            try:
                scraper = GreenhouseScraper(identifier)
                jobs = scraper.fetch_jobs()
                
                if jobs:
                    logger.info(f"Fetched {len(jobs)} jobs from {company_name}, filtering...")
                    
                    for job_data in jobs:
                        # STEP 1: Filter by recency FIRST (posted in last 30 minutes)
                        if not is_recent_job(job_data.get('updated_at'), max_age_minutes=settings.MAX_JOB_AGE_MINUTES):
                            filtered_out_count += 1
                            continue
                        
                        # STEP 2: Apply location/title/role filters
                        should_save, match_score = job_filter.should_process(job_data)
                        
                        if not should_save:
                            filtered_out_count += 1
                            continue
                        
                        # Add match score to job data
                        if match_score is not None:
                            job_data['match_score'] = match_score
                        
                        # Only save jobs that pass ALL filters
                        job, is_new = upsert_job(db, job_data)
                        
                        if is_new:
                            new_jobs_count += 1
                        else:
                            updated_jobs_count += 1
                else:
                    logger.warning(f"No jobs found for {company_name}")
                    
            except Exception as e:
                logger.error(f"Failed to scrape {company_name}: {e}")
                continue
        
        logger.info(f"Scraping complete! New: {new_jobs_count}, Updated: {updated_jobs_count}, Filtered: {filtered_out_count}")
        
        return new_jobs_count, updated_jobs_count, filtered_out_count
        
    finally:
        db.close()


def show_new_jobs(hours=1.0):
    """Show jobs discovered in the last N hours."""
    db = SessionLocal()
    
    try:
        new_jobs = get_new_jobs_since(db, hours=hours)
        
        if new_jobs:
            # Dynamic message based on time
            if hours >= 24:
                time_str = f"{int(hours/24)} day(s)"
            else:
                time_str = f"{hours:.1f} hour(s)"
            print(f"\nNew jobs discovered in the last {time_str}:")
            print("="*60)
            
            for job in new_jobs:
                match_str = f" (Match: {job.match_score}%)" if job.match_score else ""
                posted_str = f" Posted: {job.posted_at}" if job.posted_at else ""
                print(f"\n{job.title}{match_str}")
                print(f"  Company: {job.company}")
                print(f"  Location: {job.location}")
                print(f"  URL: {job.url}")
                print(f" {posted_str}")
        else:
            print(f"\nNo new jobs found in the last {hours} hour(s).")
            
    finally:
        db.close()


def main():
    """Main entry point."""
    new_count, updated_count, filtered_count = scrape_all_companies()
    
    print("\n" + "="*60)
    print(f"SCRAPING SUMMARY")
    print("="*60)
    print(f"New jobs saved: {new_count}")
    print(f"Updated jobs: {updated_count}")
    print(f"Filtered out (old or irrelevant): {filtered_count}")
    print("="*60)
    
    if new_count > 0:
        db = SessionLocal()
        try:
            max_age_hours = settings.MAX_JOB_AGE_MINUTES / 60
            new_jobs = get_new_jobs_since(db, hours=max_age_hours)
        
            # Send Telegram notification
            send_telegram_notification(new_jobs)
        
            show_new_jobs(hours=max_age_hours)
        finally:
            db.close()
        # Show jobs from the same time window we used for filtering
        max_age_hours = settings.MAX_JOB_AGE_MINUTES / 60
        show_new_jobs(hours=max_age_hours)


if __name__ == "__main__":
    main()