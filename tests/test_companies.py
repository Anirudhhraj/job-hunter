"""Test all companies in config to verify they work."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import load_companies
from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.ashby import AshbyScraper
from src.scrapers.smartrecruiters import SmartRecruitersScraper
from src.scrapers.recruitee import RecruiteeScraper
import requests
from src.scrapers.lever import LeverScraper  


# ANSI color codes
GREEN = '\033[92m'
RED = '\033[91m'
RESET = '\033[0m'


def test_greenhouse_api(identifier):
    """Test if Greenhouse API endpoint exists."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{identifier}/jobs"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False


def test_ashby_api(identifier):
    """Test if Ashby API endpoint exists."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{identifier}"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False
    
def test_smartrecruiters_api(identifier):
    """Test if SmartRecruiters API endpoint exists."""
    url = f"https://api.smartrecruiters.com/v1/companies/{identifier}/postings"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False
    
def test_recruitee_api(identifier):
    """Test if Recruitee API endpoint exists."""
    url = f"https://{identifier}.recruitee.com/api/offers"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False
    
def test_lever_api(identifier):
    """Test if Lever API endpoint exists."""
    url = f"https://api.lever.co/v0/postings/{identifier}"
    try:
        response = requests.get(url, timeout=10)
        return response.status_code == 200
    except:
        return False


def test_all_companies():
    """Test each company returns valid response."""
    companies = load_companies()
    
    working = []
    broken = []
    
    print(f"\n{'='*60}")
    print(f"Testing {len(companies)} companies...")
    print(f"{'='*60}\n")
    
    for name, config in companies.items():
        ats_type = config['ats']
        identifier = config['identifier']
        
        # Test API based on ATS type
        if ats_type == 'greenhouse':
            api_works = test_greenhouse_api(identifier)
        elif ats_type == 'ashby':
            api_works = test_ashby_api(identifier)
        elif ats_type == 'smartrecruiters':
            api_works = test_smartrecruiters_api(identifier)
        elif ats_type == 'recruitee':
            api_works = test_recruitee_api(identifier)
        elif ats_type == 'lever':
            api_works = test_lever_api(identifier)

        else:
            print(f"{RED}✗ FAIL{RESET} {name}: Unknown ATS type '{ats_type}'")
            broken.append(name)
            continue
        
        if not api_works:
            broken.append(name)
            print(f"{RED}✗ FAIL{RESET} {name}: API not found (404) - {ats_type}")
            continue
        
        # API works, test scraper
        try:
            if ats_type == 'greenhouse':
                scraper = GreenhouseScraper(identifier)
            elif ats_type == 'ashby':
                scraper = AshbyScraper(identifier)
            elif ats_type == 'smartrecruiters':
                scraper = SmartRecruitersScraper(identifier)
            elif ats_type == 'recruitee':
                scraper = RecruiteeScraper(identifier)
            elif ats_type == 'lever':
                scraper = LeverScraper(identifier)
            
            jobs = scraper.fetch_jobs()
            working.append(name)
            
            job_count = len(jobs) if jobs else 0
            print(f"{GREEN}✓ PASS{RESET} {name} ({ats_type}): {job_count} jobs")
                
        except Exception as e:
            broken.append(name)
            error_msg = str(e)[:80]
            print(f"{RED}✗ FAIL{RESET} {name}: {error_msg}")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"{GREEN}Working: {len(working)}{RESET}")
    print(f"{RED}Broken: {len(broken)}{RESET}")
    print(f"{'='*60}\n")
    
    if broken:
        print(f"{RED}Companies to remove:{RESET}")
        for company in broken:
            print(f"  - {company}")
        print()
        print(f"{RED}TEST FAILED: {len(broken)} companies have broken APIs{RESET}")
        sys.exit(1)
    else:
        print(f"{GREEN}ALL TESTS PASSED - {len(working)} companies verified{RESET}")
        sys.exit(0)


if __name__ == "__main__":
    test_all_companies()