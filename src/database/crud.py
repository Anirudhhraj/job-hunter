"""Database CRUD operations."""
import json
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from src.database.models import Job
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def get_job_by_url(db: Session, url: str) -> Optional[Job]:
    """Get a job by its URL."""
    return db.query(Job).filter(Job.url == url).first()


def create_job(db: Session, job_data: Dict[str, Any]) -> Job:
    """
    Create a new job in the database.
    
    Args:
        db: Database session
        job_data: Job data dictionary from scraper
        
    Returns:
        Created Job object
    """
    # Convert lists/dicts to JSON strings
    departments_json = json.dumps(job_data.get('departments', []))
    metadata_json = json.dumps(job_data.get('metadata', {}))
    
    job = Job(
        job_id=job_data['job_id'],
        title=job_data['title'],
        company=job_data['company'],
        location=job_data['location'],
        url=job_data['url'],
        ats=job_data['ats'],
        departments=departments_json,
        extra_data=metadata_json,
        match_score=job_data.get('match_score')  # NEW
    )
    
    db.add(job)
    db.commit()
    db.refresh(job)
    
    match_info = f" (match: {job.match_score}%)" if job.match_score else ""
    logger.info(f"Created new job: {job.title} at {job.company}{match_info}")
    return job

def update_job(db: Session, job: Job) -> Job:
    """
    Update last_seen timestamp for existing job.
    
    Args:
        db: Database session
        job: Job object to update
        
    Returns:
        Updated Job object
    """
    from datetime import datetime
    job.last_seen = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job


def upsert_job(db: Session, job_data: Dict[str, Any]) -> tuple[Job, bool]:
    """
    Insert job if new, or update if exists.
    
    Args:
        db: Database session
        job_data: Job data dictionary from scraper
        
    Returns:
        Tuple of (Job object, is_new boolean)
    """
    try:
        existing_job = get_job_by_url(db, job_data['url'])
        
        if existing_job:
            update_job(db, existing_job)
            return existing_job, False
        else:
            new_job = create_job(db, job_data)
            return new_job, True
    except Exception as e:
        logger.error(f"Error in upsert_job: {e}")
        logger.error(f"Job data: {job_data}")
        db.rollback()
        raise

def get_new_jobs_since(db: Session, company: str = None, hours: int = 24) -> List[Job]:
    """
    Get jobs that were first seen in the last N hours.
    
    Args:
        db: Database session
        company: Optional company filter
        hours: Number of hours to look back
        
    Returns:
        List of Job objects
    """
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    
    query = db.query(Job).filter(Job.first_seen >= cutoff)
    
    if company:
        query = query.filter(Job.company == company)
    
    return query.all()


def get_all_active_jobs(db: Session) -> List[Job]:
    """Get all active jobs."""
    return db.query(Job).filter(Job.is_active == True).all()
