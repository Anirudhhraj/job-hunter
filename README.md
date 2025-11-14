# Job Hunter

Automated scraper for entry-level Data Analyst/Engineer jobs. Runs every 10-30 min, sends Telegram alerts.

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

## Required Secrets (GitHub Settings → Secrets)

- `DATABASE_URL` - PostgreSQL connection string
- `TELEGRAM_BOT_TOKEN` - From BotFather
- `TELEGRAM_CHAT_ID` - Your Telegram ID
- `MAX_JOB_AGE_MINUTES` - Default: 30

## Configuration

Edit `src/config/companies.yaml` - add/remove companies
Edit `src/config/filters.yaml` - modify job filters

## Test Companies
```powershell
python tests\test_companies.py
```

## Structure

- `src/scrapers/` - API scrapers
- `src/config/` - Companies & filters
- `scripts/` - Executable scripts
- `.github/workflows/` - CI/CD automation

Monitors 26 companies | Finds jobs within 10-30 min of posting | 99.7% filter rate