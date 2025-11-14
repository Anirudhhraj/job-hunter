"""Lever ATS scraper implementation."""
from typing import List, Dict, Any
from src.scrapers.base import BaseScraper


class LeverScraper(BaseScraper):
    """Scraper for Lever ATS job boards."""
    
    BASE_URL = "https://api.lever.co/v0/postings"
    
    def get_jobs_url(self) -> str:
        """Construct the Lever API URL for this company."""
        return f"{self.BASE_URL}/{self.company_name}"
    
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """Parse Lever API response into standardized format."""
        jobs = []
        
        # Lever returns a list of jobs directly (not nested in a 'jobs' key)
        job_list = response_data if isinstance(response_data, list) else []
        
        for job in job_list:
            try:
                # Extract location info
                location_name = job.get('categories', {}).get('location', 'Unknown')
                
                # Extract team/department
                team = job.get('categories', {}).get('team', '')
                
                # Convert Unix timestamp (milliseconds) to ISO format
                created_at_ms = job.get('createdAt')
                created_at_iso = None
                if created_at_ms:
                    try:
                        from datetime import datetime
                        # Convert milliseconds to seconds, then to ISO format
                        dt = datetime.utcfromtimestamp(created_at_ms / 1000)
                        created_at_iso = dt.isoformat() + 'Z'
                    except Exception as e:
                        self.logger.warning(f"Failed to convert timestamp {created_at_ms}: {e}")
                
                # Standardize the job data
                standardized_job = {
                    'job_id': job.get('id'),
                    'title': job.get('text'),
                    'company': self.company_name,
                    'location': location_name,
                    'url': job.get('hostedUrl'),
                    'ats': 'lever',
                    'departments': [team] if team else [],
                    'updated_at': created_at_iso,  # Now in ISO format
                    'metadata': {
                        'created_at': created_at_iso,
                        'apply_url': job.get('applyUrl'),
                        'commitment': job.get('categories', {}).get('commitment'),
                        'level': job.get('categories', {}).get('level'),
                    }
                }
                
                jobs.append(standardized_job)
                
            except Exception as e:
                self.logger.warning(f"Failed to parse job {job.get('id')}: {e}")
                continue
        
        return jobs