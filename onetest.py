"""
BATCH COMPANY VALIDATOR
Tests all companies from exhaustive list and saves working ones to newlyfound.yaml

USAGE:
1. Copy the YAML sections from exhaustive_companies.txt
2. Paste them into a file called 'companies_to_test.yaml' (create this file)
3. Run: python batch_test.py
4. Wait for results (will take ~30-60 minutes with rate limiting)
5. Copy working companies from newlyfound.yaml to your main companies.yaml
"""

import sys
from pathlib import Path
import time
import yaml
import requests

# Add your project to path
sys.path.insert(0, str(Path(__file__).parent))

from src.scrapers.greenhouse import GreenhouseScraper
from src.scrapers.ashby import AshbyScraper
from src.scrapers.lever import LeverScraper
from src.scrapers.smartrecruiters import SmartRecruitersScraper
from src.scrapers.recruitee import RecruiteeScraper

# ANSI colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def test_company(name, ats, identifier):
    """Test if a company returns valid jobs."""
    try:
        # Create appropriate scraper
        if ats == 'greenhouse':
            scraper = GreenhouseScraper(identifier)
        elif ats == 'ashby':
            scraper = AshbyScraper(identifier)
        elif ats == 'lever':
            scraper = LeverScraper(identifier)
        elif ats == 'smartrecruiters':
            scraper = SmartRecruitersScraper(identifier)
        elif ats == 'recruitee':
            scraper = RecruiteeScraper(identifier)
        else:
            return False, 0, f"Unknown ATS: {ats}"
        
        # Fetch jobs
        jobs = scraper.fetch_jobs()
        
        if jobs and len(jobs) > 0:
            return True, len(jobs), None
        return False, 0, "No jobs found"
        
    except Exception as e:
        return False, 0, str(e)


def batch_validate(input_file='companies_to_test.yaml', output_file='newlyfound.yaml'):
    """Validate all companies and save working ones."""
    
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}BATCH COMPANY VALIDATOR{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")
    
    # Load companies to test
    try:
        with open(input_file, 'r') as f:
            data = yaml.safe_load(f)
            companies_to_test = data.get('companies', data)  # Handle both formats
    except FileNotFoundError:
        print(f"{RED}✗ File not found: {input_file}{RESET}")
        print(f"\n{YELLOW}INSTRUCTIONS:{RESET}")
        print(f"1. Create a file called '{input_file}'")
        print(f"2. Copy YAML sections from exhaustive_companies.txt into it")
        print(f"3. Make sure it starts with 'companies:' or just list companies directly")
        print(f"4. Run this script again")
        return
    except Exception as e:
        print(f"{RED}✗ Error loading {input_file}: {e}{RESET}")
        return
    
    total = len(companies_to_test)
    print(f"Testing {BLUE}{total}{RESET} companies...\n")
    print(f"{YELLOW}This will take approximately {total * 0.5 / 60:.0f} minutes with rate limiting{RESET}\n")
    
    working_companies = {}
    failed_companies = []
    
    for i, (name, config) in enumerate(companies_to_test.items(), 1):
        ats = config.get('ats', '').lower()
        identifier = config.get('identifier', '')
        
        if not ats or not identifier:
            print(f"{RED}✗ SKIP{RESET} [{i}/{total}] {name}: Missing ATS or identifier")
            failed_companies.append((name, "Missing config"))
            continue
        
        # Test the company
        is_valid, job_count, error = test_company(name, ats, identifier)
        
        if is_valid:
            working_companies[name] = {
                'ats': ats,
                'identifier': identifier
            }
            print(f"{GREEN}✓ PASS{RESET} [{i}/{total}] {name} ({ats}): {job_count} jobs")
        else:
            failed_companies.append((name, error))
            print(f"{RED}✗ FAIL{RESET} [{i}/{total}] {name} ({ats}): {error[:50]}")
        
        # Rate limiting - 0.5 seconds between requests
        if i < total:
            time.sleep(0.5)
        
        # Progress update every 20 companies
        if i % 20 == 0:
            print(f"\n{BLUE}Progress: {i}/{total} tested, {len(working_companies)} working{RESET}\n")
    
    # Save results
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}SAVING RESULTS{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")
    
    if working_companies:
        # Save to YAML
        output_data = {'companies': working_companies}
        
        with open(output_file, 'w') as f:
            yaml.dump(output_data, f, default_flow_style=False, sort_keys=False)
        
        print(f"{GREEN}✓ Saved {len(working_companies)} working companies to {output_file}{RESET}\n")
        
        # Print summary by ATS
        ats_counts = {}
        for name, config in working_companies.items():
            ats = config['ats']
            ats_counts[ats] = ats_counts.get(ats, 0) + 1
        
        print(f"{BLUE}Breakdown by ATS:{RESET}")
        for ats, count in sorted(ats_counts.items()):
            print(f"  {ats}: {count} companies")
    else:
        print(f"{YELLOW}⚠ No working companies found{RESET}")
    
    # Print failed summary
    if failed_companies:
        print(f"\n{RED}Failed: {len(failed_companies)} companies{RESET}")
        
        # Save failed list for reference
        with open('failed_companies.txt', 'w') as f:
            for name, error in failed_companies:
                f.write(f"{name}: {error}\n")
        print(f"{YELLOW}→ Failed companies saved to failed_companies.txt{RESET}")
    
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{GREEN}VALIDATION COMPLETE!{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")
    print(f"Next steps:")
    print(f"1. Open {output_file}")
    print(f"2. Copy the companies section")
    print(f"3. Paste into your main companies.yaml")
    print()


if __name__ == "__main__":
    batch_validate()