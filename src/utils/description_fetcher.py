"""Fetch job descriptions for tailoring (separate from main scraper)."""
import requests
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def fetch_greenhouse_description(company, job_id):
    """Fetch full description from Greenhouse single job endpoint."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs/{job_id}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get('content', '')
    except Exception as e:
        logger.error(f"Failed to fetch Greenhouse description: {e}")
    
    return ''


def fetch_ashby_description(company, job_id):
    """Fetch description from Ashby (already in main response)."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            # Find the specific job
            for job in data.get('jobs', []):
                if job.get('id') == job_id:
                    return job.get('descriptionPlain', '')
    except Exception as e:
        logger.error(f"Failed to fetch Ashby description: {e}")
    
    return ''


def fetch_lever_description(company, job_id):
    """Fetch description from Lever (already in main response)."""
    url = f"https://api.lever.co/v0/postings/{company}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            # Find the specific job
            for job in data:
                if job.get('id') == job_id:
                    return job.get('descriptionPlain', job.get('description', ''))
    except Exception as e:
        logger.error(f"Failed to fetch Lever description: {e}")
    
    return ''


def fetch_recruitee_description(company, job_id):
    """Fetch description from Recruitee (already in main response)."""
    url = f"https://{company}.recruitee.com/api/offers"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            # Find the specific job
            for job in data.get('offers', []):
                if str(job.get('id')) == str(job_id):
                    return job.get('description', '')
    except Exception as e:
        logger.error(f"Failed to fetch Recruitee description: {e}")
    
    return ''


def fetch_job_description(job):
    """Fetch description for any job based on ATS type."""
    
    if job.ats == 'greenhouse':
        return fetch_greenhouse_description(job.company, job.job_id)
    
    elif job.ats == 'ashby':
        return fetch_ashby_description(job.company, job.job_id)
    
    elif job.ats == 'lever':
        return fetch_lever_description(job.company, job.job_id)
    
    elif job.ats == 'recruitee':
        return fetch_recruitee_description(job.company, job.job_id)
    
    elif job.ats == 'smartrecruiters':
        # SmartRecruiters doesn't have descriptions in API
        logger.warning(f"SmartRecruiters job {job.job_id} - no description available")
        return ''
    
    return ''