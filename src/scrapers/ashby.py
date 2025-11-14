"""Ashby ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class AshbyScraper(BaseScraper):
    """Scraper for Ashby ATS job boards."""
    
    BASE_URL = "https://api.ashbyhq.com/posting-api/job-board"
    
    def get_jobs_url(self) -> str:
        """Construct the Ashby API URL for this company."""
        return f"{self.BASE_URL}/{self.company_name}"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """Parse Ashby API response into standardized format."""
        jobs = []
        
        # Ashby returns jobs under 'jobs' key
        job_list = response_data.get('jobs', [])
        
        for job in job_list:
            try:
                # Extract location info
                location_name = job.get('location', 'Unknown')
                
                # Standardize the job data
                standardized_job = {
                    'job_id': job.get('id'),
                    'title': job.get('title'),
                    'company': self.company_name,
                    'location': location_name,
                    'url': job.get('jobUrl'),
                    'ats': 'ashby',
                    'departments': [job.get('departmentName')] if job.get('departmentName') else [],
                    'updated_at': job.get('publishedDate'),
                    'metadata': {
                        'published_date': job.get('publishedDate'),
                        'employment_type': job.get('employmentType'),
                        'is_listed': job.get('isListed'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job {job.get('id')}: {e}")
                continue
        
        return jobs