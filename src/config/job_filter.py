"""Job filtering logic to only process relevant jobs."""
import yaml
from pathlib import Path
from typing import Dict, Any
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class JobFilter:
    """Filter jobs based on criteria in filters.yaml"""
    
    def __init__(self):
        """Load filter configuration."""
        config_path = Path(__file__).parent / "filters.yaml"
        
        try:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            logger.info("Loaded job filter configuration")
        except Exception as e:
            logger.error(f"Failed to load filters.yaml: {e}")
            self.config = {}
    
    def _match_any(self, text: str, keywords: list) -> bool:
        """Check if any keyword appears in text (case-insensitive)."""
        if not text or not keywords:
            return False
        
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)
    
    def _location_matches(self, location: str) -> bool:
        """Check if location is in US."""
        if not location:
            return False
        
        location_config = self.config.get('locations', {})
        
        # Check exclusions first
        exclude = location_config.get('exclude', [])
        if self._match_any(location, exclude):
            return False
        
        # Check inclusions
        include = location_config.get('include', [])
        return self._match_any(location, include)
    
    def _is_entry_level_or_intern(self, title: str) -> bool:
        """Check if title indicates entry-level or internship."""
        entry_keywords = [
            "Entry Level", "New Grad", "Graduate", "Junior", "Associate",
            "Intern", "Internship", "Co-op", "Coop",
            "Spring 2025", "Spring 2026", "Summer 2025", "Summer 2026", "Fall 2025",
            "2025 Start", "2026 Start"
        ]
        return self._match_any(title, entry_keywords)
    
    def _title_matches(self, title: str) -> bool:
        """Check if title matches criteria."""
        if not title:
            return False
        
        title_config = self.config.get('title_keywords', {})
        
        # MUST exclude senior/management roles
        exclude = title_config.get('exclude', [])
        if self._match_any(title, exclude):
            logger.debug(f"Title excluded (senior/management): {title}")
            return False
        
        # MUST be entry-level or internship
        if not self._is_entry_level_or_intern(title):
            logger.debug(f"Title excluded (not entry-level/intern): {title}")
            return False
        
        # If it's entry-level/intern and not senior, it passes
        logger.debug(f"Title passed: {title}")
        return True
    
    def should_process(self, job_data: Dict[str, Any]) -> bool:
        """
        Determine if a job should be processed and stored.
        
        Args:
            job_data: Job dictionary from scraper
            
        Returns:
            True if job matches all criteria, False otherwise
        """
        title = job_data.get('title', '')
        location = job_data.get('location', '')
        
        # Check location
        if not self._location_matches(location):
            logger.debug(f"Filtered out (location): {title} - {location}")
            return False
        
        # Check title
        if not self._title_matches(title):
            logger.debug(f"Filtered out (title): {title}")
            return False
        
        logger.info(f"Job PASSED filter: {title} at {job_data.get('company')} - {location}")
        return True


# Create singleton instance
job_filter = JobFilter()