"""Test all companies in config to verify they work."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.companies import load_companies
from src.scrapers.greenhouse import GreenhouseScraper
import requests


# ANSI color codes
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'


def test_company_api(identifier):
    """Test if company API endpoint exists (returns 200 or 404)."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{identifier}/jobs"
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
        if config['ats'] != 'greenhouse':
            continue
        
        identifier = config['identifier']
        
        # Test API endpoint directly
        if not test_company_api(identifier):
            broken.append(name)
            print(f"{RED}✗ FAIL{RESET} {name}: API not found (404)")
            continue
        
        # API works, now test scraper
        try:
            scraper = GreenhouseScraper(identifier)
            jobs = scraper.fetch_jobs()
            working.append(name)
            
            if jobs and len(jobs) > 0:
                print(f"{GREEN}✓ PASS{RESET} {name}: {len(jobs)} jobs")
            else:
                print(f"{GREEN}✓ PASS{RESET} {name}: 0 jobs (valid API, not hiring)")
                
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
        print(f"{RED}Companies to remove from config:{RESET}")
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