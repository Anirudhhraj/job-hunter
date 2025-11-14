"""Telegram notification system with optimized formatting and timestamps."""
import requests
from typing import List
from datetime import datetime
from src.database.models import Job
from src.utils.logger import setup_logger
import os

logger = setup_logger(__name__)


def get_time_ago(posted_at):
    """
    Calculate how long ago a job was posted.
    
    Args:
        posted_at: datetime object of when job was posted
        
    Returns:
        Human-readable string like "3 min ago" or "2 hours ago"
    """
    if not posted_at:
        return "Just now"
    
    # Make sure posted_at is timezone-naive for comparison
    if posted_at.tzinfo:
        posted_at = posted_at.replace(tzinfo=None)
    
    now = datetime.utcnow()
    delta = now - posted_at
    
    total_seconds = int(delta.total_seconds())
    
    if total_seconds < 60:
        return "Just now"
    elif total_seconds < 3600:  # Less than 1 hour
        minutes = total_seconds // 60
        return f"{minutes} min ago"
    elif total_seconds < 86400:  # Less than 1 day
        hours = total_seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    else:
        days = total_seconds // 86400
        return f"{days} day{'s' if days != 1 else ''} ago"


def format_job_message(job: Job, index: int) -> str:
    """
    Format a single job for the notification message.
    
    Args:
        job: Job object from database
        index: Position in the list (1-indexed)
        
    Returns:
        Formatted job string
    """
    # Get time ago from API post time
    time_ago_posted = get_time_ago(job.posted_at)
    
    # Get time ago from when WE first discovered it
    time_ago_discovered = get_time_ago(job.first_seen)
    
    # Format match score if available
    match_str = f" ({job.match_score}% match)" if job.match_score else ""
    
    # Build the message
    msg = f"{index}. <b>{job.title}</b>{match_str}\n"
    msg += f"   🏢 {job.company}\n"
    msg += f"   📍 {job.location}\n"
    
    # Show both timestamps for context
    if job.posted_at and job.first_seen:
        # If discovered within 5 min of posting, just show one timestamp
        delta = (job.first_seen - job.posted_at).total_seconds() if job.posted_at.tzinfo is None else (job.first_seen.replace(tzinfo=None) - job.posted_at.replace(tzinfo=None)).total_seconds()
        if abs(delta) < 300:  # Within 5 minutes
            msg += f"   ⚡ <i>Posted {time_ago_posted}</i>\n"
        else:
            msg += f"   ⚡ <i>Posted {time_ago_posted}, found {time_ago_discovered}</i>\n"
    elif job.posted_at:
        msg += f"   ⚡ <i>Posted {time_ago_posted}</i>\n"
    else:
        msg += f"   ⚡ <i>Discovered {time_ago_discovered}</i>\n"
    
    msg += f"   🔗 {job.url}\n"
    
    return msg


def send_telegram_notification(jobs: List[Job]):
    """Send optimized Telegram notification with new jobs."""
    if not jobs:
        return
    
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        logger.error("Telegram credentials not configured")
        return
    
    # Sort jobs by posted time (most recent first)
    sorted_jobs = sorted(jobs, key=lambda j: j.posted_at or datetime.min, reverse=True)
    
    # Build message header
    job_count = len(sorted_jobs)
    message = f"🚨 <b>{job_count} New Job{'s' if job_count != 1 else ''} Found!</b>\n\n"
    
    # Add each job
    for idx, job in enumerate(sorted_jobs, 1):
        message += format_job_message(job, idx)
        if idx < len(sorted_jobs):
            message += "\n"  # Space between jobs
    
    # Add footer with summary
    if job_count > 3:
        message += f"\n💡 <i>Showing {job_count} new opportunities</i>"
    
    # Send via Telegram API
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        logger.info(f"Telegram notification sent with {job_count} job(s)")
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}")