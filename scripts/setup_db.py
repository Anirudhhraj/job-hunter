"""Initialize the database."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import init_db
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def main():
    """Initialize the database."""
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized successfully!")
    print("\nDatabase is ready. Tables created:")
    print("  - jobs")


if __name__ == "__main__":
    main()