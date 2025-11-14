"""SmartRecruiters ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class SmartRecruitersScraper(BaseScraper):
    """Scraper for SmartRecruiters ATS job boards."""
    
    BASE_URL = "https://api.smartrecruiters.com/v1/companies"
    
    def get_jobs_url(self) -> str:
        """Construct SmartRecruiters API URL."""
        return f"{self.BASE_URL}/{self.company_name}/postings"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """Parse SmartRecruiters API response."""
        jobs = []
        
        job_list = response_data.get('content', [])
        
        for job in job_list:
            try:
                location = job.get('location', {})
                location_str = location.get('fullLocation', 'Unknown')
                
                standardized_job = {
                    'job_id': job.get('id'),
                    'title': job.get('name'),
                    'company': self.company_name,
                    'location': location_str,
                    'url': job.get('ref'),
                    'ats': 'smartrecruiters',
                    'departments': [job.get('department', {}).get('label')] if job.get('department') else [],
                    'updated_at': job.get('releasedDate'),
                    'metadata': {
                        'posted_date': job.get('releasedDate'),
                        'ref_number': job.get('refNumber'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job: {e}")
                continue
        
        return jobs