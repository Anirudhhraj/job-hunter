"""Database models for job storage."""
from datetime import datetime
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, Text, Integer, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from src.config.settings import settings

Base = declarative_base()


class Job(Base):
    """Job posting model."""
    
    __tablename__ = 'jobs'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(255), nullable=False, index=True)
    
    # Job details
    title = Column(String(500), nullable=False)
    company = Column(String(255), nullable=False, index=True)
    location = Column(String(500))
    url = Column(Text, nullable=False, unique=True)
    
    # ATS info
    ats = Column(String(50), nullable=False)
    
    # Tracking
    first_seen = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    
    # Resume matching
    match_score = Column(Float, nullable=True)  
    posted_at = Column(DateTime, nullable=True)  # When company posted it

    
    # Metadata (stored as JSON string)
    departments = Column(Text)
    extra_data = Column(Text)
    
    def __repr__(self):
        return f"<Job(title='{self.title}', company='{self.company}', match={self.match_score}%)>"


# Database engine and session
engine = create_engine(settings.DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Initialize the database (create tables)."""
    Base.metadata.create_all(engine)


def get_db():
    """Get a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()