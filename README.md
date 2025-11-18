# Job Hunter

Automated scraper for entry-level Data Analyst/Engineer jobs. Monitors 213 companies across 5 ATS platforms with timezone-optimized scheduling and AI resume tailoring.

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

## GitHub Secrets

- `DATABASE_URL` - PostgreSQL (Supabase)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` - From @BotFather
- `GOOGLE_API_KEY` - Gemini API for resume tailoring
- `MAX_JOB_AGE_MINUTES` - Default: 30

## Config

`src/config/companies.yaml` - 213 companies (Greenhouse, Ashby, Lever, SmartRecruiters, Recruitee)  
`src/config/filters.yaml` - US-only, entry-level filters  
`data/resume.tex` - LaTeX resume for auto-tailoring

## Test
```powershell
python tests\test_companies.py
```

## Structure
```
src/scrapers/     # 5 ATS scrapers
src/config/       # Companies + filters
src/database/     # PostgreSQL storage
scripts/          # Main runners
.github/workflows # Dual workflow: scrape + tailor
```

**Performance:** 213 companies | ~13K jobs scraped | 5-15 min detection | Auto-tailored resumes via Gemini