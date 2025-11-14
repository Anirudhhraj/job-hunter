"""Recruitee ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class RecruiteeScraper(BaseScraper):
    """Scraper for Recruitee ATS job boards."""
    
    def get_jobs_url(self) -> str:
        """Construct Recruitee API URL - uses subdomain format."""
        return f"https://{self.company_name}.recruitee.com/api/offers"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """Parse Recruitee API response."""
        jobs = []
        
        offers = response_data.get('offers', [])
        
        for job in offers:
            try:
                standardized_job = {
                    'job_id': str(job.get('id')),
                    'title': job.get('title'),
                    'company': self.company_name,
                    'location': job.get('location', 'Unknown'),
                    'url': job.get('careers_url'),
                    'ats': 'recruitee',
                    'departments': [job.get('department')] if job.get('department') else [],
                    'updated_at': job.get('created_at'),
                    'metadata': {
                        'created_at': job.get('created_at'),
                        'employment_type': job.get('employment_type'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job: {e}")
                continue
        
        return jobs