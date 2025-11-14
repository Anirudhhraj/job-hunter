"""Time utilities for job recency filtering."""
from datetime import datetime, timedelta, timezone
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def parse_iso_timestamp(timestamp_str):
    """Parse ISO format timestamp from API (handles multiple formats)."""
    if not timestamp_str:
        return None
    
    try:
        # Format 1: ISO with 'Z' suffix (2025-11-14T12:00:00Z)
        if timestamp_str.endswith('Z'):
            timestamp_str = timestamp_str[:-1] + '+00:00'
            dt = datetime.fromisoformat(timestamp_str)
        
        # Format 2: Space-separated with 'UTC' suffix (2025-11-12 10:14:01 UTC)
        elif ' UTC' in timestamp_str:
            timestamp_str = timestamp_str.replace(' UTC', '')
            dt = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
        
        # Format 3: ISO with timezone offset (2025-11-12T20:50:33-05:00)
        else:
            dt = datetime.fromisoformat(timestamp_str)
        
        # Convert to UTC and make timezone-naive for consistent comparison
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        
        return dt
        
    except (ValueError, AttributeError) as e:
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
    
    # Calculate age (posted_time is already timezone-naive UTC)
    age = datetime.utcnow() - posted_time
    is_recent = age <= timedelta(minutes=max_age_minutes)
    
    if not is_recent:
        logger.debug(f"Job too old: {age.total_seconds()/60:.1f} minutes")
    
    return is_recent