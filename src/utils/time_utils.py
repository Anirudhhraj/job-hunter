"""Time utilities for job recency filtering."""
from datetime import datetime, timedelta
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def parse_iso_timestamp(timestamp_str):
    """Parse ISO format timestamp from API."""
    if not timestamp_str:
        return None
    
    try:
        # Handle both formats: with/without milliseconds
        if '.' in timestamp_str:
            return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        else:
            return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except Exception as e:
        logger.warning(f"Failed to parse timestamp {timestamp_str}: {e}")
        return None


def is_recent_job(updated_at_str, max_age_minutes=30):
    """
    Check if job was posted recently.
    
    Args:
        updated_at_str: ISO timestamp string from API
        max_age_minutes: Maximum age in minutes to consider "recent"
        
    Returns:
        True if job is recent, False otherwise
    """
    if not updated_at_str:
        return True  # If no timestamp, assume it's new (safe default)
    
    posted_time = parse_iso_timestamp(updated_at_str)
    if not posted_time:
        return True  # Parse failed, assume new
    
    # Make posted_time timezone-naive for comparison
    if posted_time.tzinfo:
        posted_time = posted_time.replace(tzinfo=None)
    
    age = datetime.utcnow() - posted_time
    is_recent = age <= timedelta(minutes=max_age_minutes)
    
    if not is_recent:
        logger.debug(f"Job too old: {age.total_seconds()/60:.1f} minutes")
    
    return is_recent