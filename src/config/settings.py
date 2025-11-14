"""Configuration management for the job hunter application."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings:
    """Application settings loaded from environment variables."""
    
    # Project paths
    BASE_DIR = Path(__file__).parent.parent.parent
    DATA_DIR = BASE_DIR / "data"
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # Scraper settings
    SCRAPE_INTERVAL_MINUTES = int(os.getenv("SCRAPE_INTERVAL_MINUTES", "15"))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    REQUEST_TIMEOUT = 30  # seconds
    
    # Rate limiting (requests per minute per company)
    RATE_LIMIT_PER_MINUTE = 1

    # Job recency settings
    MAX_JOB_AGE_MINUTES = int(os.getenv("MAX_JOB_AGE_MINUTES", "300000"))
    
    # Database (will add later)
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR}/jobs.db")


# Create a singleton instance
settings = Settings()