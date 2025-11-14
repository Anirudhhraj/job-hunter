"""Lever ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class LeverScraper(BaseScraper):
    """Scraper for Lever ATS job boards."""
    
    BASE_URL = "https://api.lever.co/v0/postings"
    
    def get_jobs_url(self) -> str:
        """
        Construct the Lever API URL for this company.
        
        Returns:
            Full API URL
        """
        return f"{self.BASE_URL}/{self.company_name}"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """
        Parse Lever API response into standardized format.
        
        Args:
            response_data: JSON response from Lever API (can be list or dict)
            
        Returns:
            List of standardized job dictionaries
        """
        jobs = []
        
        # Lever returns a list directly, not wrapped in an object
        job_list = response_data if isinstance(response_data, list) else []
        
        for job in job_list:
            try:
                # Extract location info
                categories = job.get('categories', {})
                location = categories.get('location', 'Unknown')
                team = categories.get('team', '')
                
                # Standardize the job data
                standardized_job = {
                    'job_id': job.get('id'),
                    'title': job.get('text'),
                    'company': self.company_name,
                    'location': location,
                    'url': job.get('hostedUrl'),
                    'ats': 'lever',
                    'departments': [team] if team else [],
                    'metadata': {
                        'created_at': job.get('createdAt'),
                        'commitment': categories.get('commitment', ''),
                        'apply_url': job.get('applyUrl'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job {job.get('id')}: {e}")
                continue
        
        return jobs