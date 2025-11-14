"""Job filtering logic to only process relevant jobs."""
import yaml
from pathlib import Path
from typing import Dict, Any
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class JobFilter:
    """Filter jobs based on criteria in filters.yaml and optional resume matching."""
    
    def __init__(self):
        """Load filter configuration and check for resume."""
        config_path = Path(__file__).parent / "filters.yaml"
        resume_path = Path(__file__).parent.parent.parent / "data" / "resume.pdf"
        
        # Load YAML config
        try:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
            logger.info("Loaded job filter configuration")
        except Exception as e:
            logger.error(f"Failed to load filters.yaml: {e}")
            self.config = {}
        
        # Check for resume and initialize matcher
        if resume_path.exists():
            logger.info(f"Resume found - enabling smart matching (min score: 30%)")
            try:
                from src.analysis.resume_matcher import ResumeMatcher
                self.matcher = ResumeMatcher(resume_path)
                self.use_resume_matching = True
                self.min_match_score = 30
            except Exception as e:
                logger.error(f"Failed to load resume matcher: {e}")
                logger.info("Falling back to keyword filtering")
                self.matcher = None
                self.use_resume_matching = False
        else:
            logger.info("No resume found - using keyword filtering only")
            self.matcher = None
            self.use_resume_matching = False
    
    def _match_any(self, text: str, keywords: list) -> bool:
        """Check if any keyword appears in text (CASE-INSENSITIVE)."""
        if not text or not keywords:
            return False
        
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)
    
    def _location_matches(self, location: str) -> bool:
        """Check if location is in US - uses YML config."""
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
    
    def _title_matches(self, title: str) -> bool:
        """Check if title matches criteria - uses YML config."""
        if not title:
            return False
        
        title_config = self.config.get('title_keywords', {})
        
        # STEP 1: Check exclusions from YML (Senior, Staff, Manager, etc.)
        exclude = title_config.get('exclude', [])
        if self._match_any(title, exclude):
            logger.debug(f"EXCLUDED: {title}")
            return False
        
        # STEP 2: Check inclusions from YML (Entry Level, Intern, etc.)
        include = title_config.get('include', [])
        if self._match_any(title, include):
            return True
        
        # Didn't match any include keywords
        logger.debug(f"EXCLUDED (no match): {title}")
        return False
    
    def _matches_target_role(self, title: str) -> bool:
        """Check if title matches specific target roles (if configured)."""
        target_roles = self.config.get('target_roles', [])
        
        # If no target roles specified, skip this check
        if not target_roles:
            return True
        
        # If target roles ARE specified, title must match one
        return self._match_any(title, target_roles)
    
    def should_process(self, job_data: Dict[str, Any]):
        """Determine if job should be saved. Returns (should_save, match_score)."""
        title = job_data.get('title', '')
        location = job_data.get('location', '')
        
        # Check location (from YML)
        if not self._location_matches(location):
            return False, None
        
        # Check title matches entry-level criteria (from YML)
        if not self._title_matches(title):
            return False, None
        
        # Check specific role match (from YML, if configured)
        if not self._matches_target_role(title):
            logger.debug(f"EXCLUDED (not target role): {title}")
            return False, None
        
        # Resume matching (if enabled) - OPTIONAL ADDITIONAL FILTER
        if self.use_resume_matching:
            job_text = f"{title} {location} {' '.join(job_data.get('departments', []))}"
            match_score = self.matcher.calculate_match(job_text)
            
            if match_score and match_score >= self.min_match_score:
                logger.info(f"Job PASSED (score: {match_score}%): {title}")
                return True, match_score
            else:
                logger.debug(f"Job filtered (score: {match_score}%): {title}")
                return False, match_score
        
        # No resume - pass if all YML criteria matched
        logger.info(f"Job PASSED: {title} at {job_data.get('company')}")
        return True, None


# Create singleton instance
job_filter = JobFilter()