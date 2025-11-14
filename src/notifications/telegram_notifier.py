"""Telegram notification system."""
import requests
from typing import List
from src.database.models import Job
from src.utils.logger import setup_logger
import os

logger = setup_logger(__name__)


def send_telegram_notification(jobs: List[Job]):
    """Send Telegram notification with new jobs."""
    if not jobs:
        return
    
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        logger.error("Telegram credentials not configured")
        return
    
    # Build message
    message = f"🚨 {len(jobs)} New Job(s) Found!\n\n"
    
    for i, job in enumerate(jobs, 1):
        message += f"{i}. {job.title}\n"
        message += f"   Company: {job.company}\n"
        message += f"   Location: {job.location}\n"
        message += f"   {job.url}\n\n"
    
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
        logger.info(f"Telegram notification sent with {len(jobs)} job(s)")
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}")


