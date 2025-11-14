# Job Hunter

Automated job scraper that monitors ATS platforms (Greenhouse, Lever) for new job postings from target companies.

## Features

- Real-time job scraping from Greenhouse ATS
- Rate limiting to respect API guidelines
- Configurable company list
- Detailed logging

## Setup

1. Clone the repository
2. Create virtual environment:
```powershell
   python -m venv venv
   venv\Scripts\activate
```

3. Install dependencies:
```powershell
   pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` and configure if needed

## Usage

Run the scraper:
```powershell
python scripts\run_scraper.py
```

## Adding Companies

Edit `src/config/companies.yaml` to add more companies to monitor.

## Project Structure
```
job-hunter/
├── src/
│   ├── config/         # Configuration files
│   ├── scrapers/       # ATS scrapers (Greenhouse, Lever)
│   ├── utils/          # Utilities (logging, rate limiting)
│   └── database/       # Database models (coming soon)
├── scripts/            # Executable scripts
└── tests/              # Unit and integration tests (coming soon)
```

## Next Steps

- [ ] Add database storage for job postings
- [ ] Add notification system
- [ ] Add job matching/filtering
- [ ] Add automated testing
- [ ] Deploy to cloud for scheduled runs