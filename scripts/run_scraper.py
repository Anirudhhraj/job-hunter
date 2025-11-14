"""Main script to run the job scraper."""
import sys
from pathlib import Path

# Add src directory to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import get_companies_by_ats
from src.scrapers.greenhouse import GreenhouseScraper
from src.database.models import SessionLocal
from src.database.crud import upsert_job, get_new_jobs_since
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def scrape_all_companies():
    """Scrape jobs from all configured companies and store in database."""
    logger.info("Starting job scraper...")
    
    db = SessionLocal()
    new_jobs_count = 0
    updated_jobs_count = 0
    
    try:
        # Get all Greenhouse companies
        greenhouse_companies = get_companies_by_ats('greenhouse')
        logger.info(f"Found {len(greenhouse_companies)} Greenhouse companies to scrape")
        
        for company in greenhouse_companies:
            company_name = company['name']
            identifier = company['identifier']
            
            try:
                scraper = GreenhouseScraper(identifier)
                jobs = scraper.fetch_jobs()
                
                if jobs:
                    logger.info(f"Processing {len(jobs)} jobs from {company_name}")
                    
                    for job_data in jobs:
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
        
        logger.info(f"Scraping complete! New: {new_jobs_count}, Updated: {updated_jobs_count}")
        
        return new_jobs_count, updated_jobs_count
        
    finally:
        db.close()


def show_new_jobs(hours=24):
    """Show jobs discovered in the last N hours."""
    db = SessionLocal()
    
    try:
        new_jobs = get_new_jobs_since(db, hours=hours)
        
        if new_jobs:
            print(f"\nJobs discovered in the last {hours} hours:")
            print("="*60)
            
            for job in new_jobs:
                print(f"\n{job.title}")
                print(f"  Company: {job.company}")
                print(f"  Location: {job.location}")
                print(f"  URL: {job.url}")
                print(f"  First seen: {job.first_seen}")
        else:
            print(f"\nNo new jobs found in the last {hours} hours.")
            
    finally:
        db.close()


def main():
    """Main entry point."""
    new_count, updated_count = scrape_all_companies()
    
    # Print summary
    print("\n" + "="*60)
    print(f"SCRAPING SUMMARY")
    print("="*60)
    print(f"New jobs: {new_count}")
    print(f"Updated jobs: {updated_count}")
    print("="*60)
    
    # Show new jobs from last 1 hours
    if new_count > 0:
        show_new_jobs(hours=1)


if __name__ == "__main__":
    main()