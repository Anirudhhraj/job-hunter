"""Greenhouse ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class GreenhouseScraper(BaseScraper):
    """Scraper for Greenhouse ATS job boards."""
    
    BASE_URL = "https://boards-api.greenhouse.io/v1/boards"
    
    def get_jobs_url(self) -> str:
        """
        Construct the Greenhouse API URL for this company.
        
        Returns:
            Full API URL
        """
        return f"{self.BASE_URL}/{self.company_name}/jobs"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """
        Parse Greenhouse API response into standardized format.
        
        Args:
            response_data: JSON response from Greenhouse API
            
        Returns:
            List of standardized job dictionaries
        """
        jobs = []
        
        for job in response_data.get('jobs', []):
            try:
                # Extract location info
                location = job.get('location', {})
                location_name = location.get('name', 'Unknown') if isinstance(location, dict) else str(location)
                
                # Standardize the job data
                standardized_job = {
                    'job_id': str(job.get('id')),
                    'title': job.get('title'),
                    'company': self.company_name,
                    'location': location_name,
                    'url': job.get('absolute_url'),
                    'ats': 'greenhouse',
                    'departments': [dept.get('name') for dept in job.get('departments', [])],
                    'metadata': {
                        'updated_at': job.get('updated_at'),
                        'requisition_id': job.get('requisition_id'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job {job.get('id')}: {e}")
                continue
        
        return jobs