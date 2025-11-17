# Job Hunter

Automated job scraper targeting entry-level Data Analyst/Engineer roles. Monitors 148 companies across 5 ATS platforms. Runs every 5-15 minutes via GitHub Actions with Telegram notifications.

## Quick Start
```powershell
git clone <repo>
cd job-hunter
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python scripts\setup_db.py
python scripts\run_scraper.py
```

## GitHub Secrets Required

- `DATABASE_URL` - PostgreSQL (Supabase)
- `TELEGRAM_BOT_TOKEN` - From @BotFather
- `TELEGRAM_CHAT_ID` - Your chat ID
- `MAX_JOB_AGE_MINUTES` - Default: 30

## Configuration

**Companies:** Edit `src/config/companies.yaml` (148 companies across Greenhouse, Ashby, Lever, SmartRecruiters, Recruitee)

**Filters:** Edit `src/config/filters.yaml` (location, title, role filters)

## Testing
```powershell
python tests\test_companies.py  # Verify all 148 companies
```

## Architecture
```
src/scrapers/        # 5 ATS scrapers (Greenhouse, Ashby, Lever, etc.)
src/config/          # Company list + job filters
src/database/        # PostgreSQL models + CRUD
src/notifications/   # Telegram alerts
scripts/             # setup_db.py, run_scraper.py
.github/workflows/   # Parallel scraping (4 jobs, ~5 sec runtime)
```

**Stats:** 148 companies | 5 ATS platforms | ~8,000 jobs scraped | ~15-30 relevant matches daily | Detection speed: 5-15 min