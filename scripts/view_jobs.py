"""View jobs in the database."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import SessionLocal

db = SessionLocal()

# Count total jobs
from src.database.models import Job
total = db.query(Job).count()
print(f"Total jobs in database: {total}\n")

# Show first 5
jobs = db.query(Job).limit(5).all()
for job in jobs:
    print(f"{job.title} at {job.company}")
    print(f"  URL: {job.url}")
    print(f"  First seen: {job.first_seen}")
    print(f"  Last seen: {job.last_seen}")
    print()

db.close()