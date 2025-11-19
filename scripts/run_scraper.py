"""Main script to run the job scraper with parallel processing."""
import sys
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import get_companies_by_ats
from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.ashby import AshbyScraper
from src.scrapers.lever import LeverScraper
from src.database.models import SessionLocal
from src.database.crud import upsert_job, get_new_jobs_since
from src.config.job_filter import job_filter
from src.utils.logger import setup_logger
from src.utils.time_utils import is_recent_job
from src.config.settings import settings
from src.scrapers.smartrecruiters import SmartRecruitersScraper
from src.scrapers.recruitee import RecruiteeScraper
from src.notifications.telegram_notifier import send_telegram_notification

logger = setup_logger(__name__)


def scrape_single_company(company):
    """
    Scrape jobs from a single company.
    Returns tuple: (company_name, jobs_list, error_message)
    """
    company_name = company['name']
    identifier = company['identifier']
    ats_type = company['ats']
    
    try:
        # Select scraper based on ATS type
        if ats_type == 'greenhouse':
            scraper = GreenhouseScraper(identifier)
        elif ats_type == 'ashby':
            scraper = AshbyScraper(identifier)
        elif ats_type == 'smartrecruiters':
            scraper = SmartRecruitersScraper(identifier)
        elif ats_type == 'recruitee':
            scraper = RecruiteeScraper(identifier)
        elif ats_type == 'lever':
            scraper = LeverScraper(identifier)
        else:
            return company_name, [], f"Unknown ATS type '{ats_type}'"
        
        jobs = scraper.fetch_jobs()
        return company_name, jobs or [], None
        
    except Exception as e:
        return company_name, [], str(e)


def scrape_all_companies():
    """Scrape jobs from all configured companies in parallel."""
    logger.info("Starting parallel job scraper with filtering enabled...")
    
    db = SessionLocal()
    new_jobs_count = 0
    updated_jobs_count = 0
    filtered_out_count = 0
    
    try:
        # Check if ATS_FILTER is set (for parallel workflow mode)
        ats_filter = os.getenv('ATS_FILTER')
        
        if ats_filter:
            # Parallel workflow mode - only scrape specified ATS
            ats_list = [ats.strip() for ats in ats_filter.split(',')]
            all_companies = []
            for ats in ats_list:
                all_companies.extend(get_companies_by_ats(ats))
            logger.info(f"ATS_FILTER={ats_filter}: Scraping {len(all_companies)} companies")
        else:
            # Original mode - scrape everything
            all_companies = (
                get_companies_by_ats('greenhouse') + 
                get_companies_by_ats('ashby') +
                get_companies_by_ats('smartrecruiters') +
                get_companies_by_ats('recruitee') +
                get_companies_by_ats('lever')
            )
            logger.info(f"Found {len(all_companies)} companies to scrape")
        
        # Scrape companies in parallel (20 workers - optimized for GitHub Actions 2-core runner)
        # I/O-bound tasks can handle 10x CPU cores safely
        with ThreadPoolExecutor(max_workers=20) as executor:
            # Submit all scraping tasks
            future_to_company = {
                executor.submit(scrape_single_company, company): company 
                for company in all_companies
            }
            
            # Process results as they complete
            for future in as_completed(future_to_company):
                company = future_to_company[future]
                company_name, jobs, error = future.result()
                
                if error:
                    logger.error(f"Failed to scrape {company_name}: {error}")
                    continue
                
                if jobs:
                    logger.info(f"Fetched {len(jobs)} jobs from {company_name}, filtering...")
                    
                    for job_data in jobs:
                        # STEP 1: Filter by recency FIRST
                        if not is_recent_job(job_data.get('updated_at'), max_age_minutes=settings.MAX_JOB_AGE_MINUTES):
                            filtered_out_count += 1
                            continue
                        
                        # STEP 2: Apply location/title/role filters
                        should_save, match_score = job_filter.should_process(job_data)
                        
                        if not should_save:
                            filtered_out_count += 1
                            continue
                        
                        # Add match score
                        if match_score is not None:
                            job_data['match_score'] = match_score
                        
                        # Save to database
                        job, is_new = upsert_job(db, job_data)
                        
                        if is_new:
                            new_jobs_count += 1
                        else:
                            updated_jobs_count += 1
                else:
                    logger.warning(f"No jobs found for {company_name}")
        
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
            print(f"\nNo new jobs found.")
            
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

            # NEW: Save job IDs to file for Workflow 2
            job_ids = [job.id for job in new_jobs]

            ats_filter = os.getenv('ATS_FILTER', 'all')
            
            with open(f'new_job_ids_{ats_filter}.txt', 'w') as f:
                f.write(','.join(map(str, job_ids)))

            with open(f'new_job_count_{ats_filter}.txt', 'w') as f:
                f.write(str(new_count))
            
            print(f"\nSaved {len(job_ids)} job IDs for tailoring")
            
            send_telegram_notification(new_jobs)
            show_new_jobs(hours=max_age_hours)
        finally:
            db.close()
    else:
        # NEW: Create empty file to signal no jobs
        with open(f'new_job_ids_{ats_filter}.txt', 'w') as f:
            f.write('')
        
        with open(f'new_job_count_{ats_filter}.txt', 'w') as f:
            f.write('0')

        print("\nNo new jobs - skipping tailoring")

if __name__ == "__main__":
    main()