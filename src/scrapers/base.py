"""Base scraper class that all ATS scrapers inherit from."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import requests
import time
from src.utils.logger import setup_logger
from src.config.settings import settings


class BaseScraper(ABC):
    """Abstract base class for all job scrapers."""
    
    def __init__(self, company_name: str):
        """
        Initialize the scraper.
        
        Args:
            company_name: Name of the company to scrape jobs from
        """
        self.company_name = company_name
        self.logger = setup_logger(f"{self.__class__.__name__}.{company_name}")
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'JobHunterBot/1.0 (Job Search Application)'
        })
        self.last_request_time = 0
    
    def _rate_limit(self):
        """Ensure we don't exceed rate limits (1 request per minute)."""
        time_since_last_request = time.time() - self.last_request_time
        min_interval = 60 / settings.RATE_LIMIT_PER_MINUTE
        
        if time_since_last_request < min_interval:
            sleep_time = min_interval - time_since_last_request
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, params: Dict = None) -> requests.Response:
        """
        Make an HTTP GET request with rate limiting and error handling.
        
        Args:
            url: The URL to request
            params: Optional query parameters
            
        Returns:
            Response object
            
        Raises:
            requests.RequestException: If request fails after retries
        """
        self._rate_limit()
        
        for attempt in range(settings.MAX_RETRIES):
            try:
                self.logger.debug(f"Making request to {url} (attempt {attempt + 1}/{settings.MAX_RETRIES})")
                response = self.session.get(
                    url,
                    params=params,
                    timeout=settings.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                return response
                
            except requests.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}/{settings.MAX_RETRIES}): {e}")
                if attempt == settings.MAX_RETRIES - 1:
                    self.logger.error(f"All retry attempts failed for {url}")
                    raise
                time.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s
    
    @abstractmethod
    def get_jobs_url(self) -> str:
        """
        Get the API URL for fetching jobs.
        
        Returns:
            The full URL to the jobs API endpoint
        """
        pass
    
    @abstractmethod
    def parse_jobs(self, response_data: Any) -> List[Dict[str, Any]]:
        """
        Parse the API response into a standardized job format.
        
        Args:
            response_data: Raw response data from the API
            
        Returns:
            List of job dictionaries with standardized fields
        """
        pass
    
    def fetch_jobs(self) -> List[Dict[str, Any]]:
        """
        Main method to fetch and parse jobs.
        
        Returns:
            List of standardized job dictionaries
        """
        try:
            self.logger.info(f"Fetching jobs for {self.company_name}")
            url = self.get_jobs_url()
            response = self._make_request(url)
            jobs = self.parse_jobs(response.json())
            self.logger.info(f"Successfully fetched {len(jobs)} jobs for {self.company_name}")
            return jobs
            
        except Exception as e:
            self.logger.error(f"Failed to fetch jobs for {self.company_name}: {e}")
            return []