"""Main script to run the job scraper."""
import sys
from pathlib import Path

# Add src directory to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import get_companies_by_ats
from src.scrapers.greenhouse import GreenhouseScraper
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def scrape_all_companies():
    """Scrape jobs from all configured companies."""
    logger.info("Starting job scraper...")
    
    all_jobs = []
    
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
                all_jobs.extend(jobs)
                logger.info(f"Successfully scraped {len(jobs)} jobs from {company_name}")
            else:
                logger.warning(f"No jobs found for {company_name}")
                
        except Exception as e:
            logger.error(f"Failed to scrape {company_name}: {e}")
            continue
    
    logger.info(f"Scraping complete! Total jobs found: {len(all_jobs)}")
    return all_jobs


def main():
    """Main entry point."""
    jobs = scrape_all_companies()
    
    # Print summary
    print("\n" + "="*60)
    print(f"SCRAPING SUMMARY")
    print("="*60)
    print(f"Total jobs found: {len(jobs)}")
    
    if jobs:
        # Group by company
        companies_dict = {}
        for job in jobs:
            company = job['company']
            if company not in companies_dict:
                companies_dict[company] = []
            companies_dict[company].append(job)
        
        print(f"\nJobs by company:")
        for company, company_jobs in companies_dict.items():
            print(f"  {company}: {len(company_jobs)} jobs")
        
        # Show a few example jobs
        print(f"\nExample jobs (first 5):")
        for i, job in enumerate(jobs[:5], 1):
            print(f"  {i}. {job['title']} at {job['company']} - {job['location']}")
            print(f"     URL: {job['url']}")
    
    print("="*60 + "\n")


if __name__ == "__main__":
    main()