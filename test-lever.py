"""Comprehensive Recruitee API test - find ALL working companies."""
import requests
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# ANSI colors
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

# EXCLUDE existing
EXISTING_RECRUITEE = {'bunq', 'semrush', 'livestorm', 'salesforce', 'calendly', 'epicgames', 'roblox'}

# 150+ potential Recruitee companies (European/SMB focused ATS)
RECRUITEE_COMPANIES = [
    # European Tech Companies
    'spotify', 'klarna', 'revolut', 'n26', 'transferwise', 'wise',
    'monzo', 'starling', 'tide', 'oaknorth', 'zopa', 'funding',
    'adyen', 'mollie', 'checkout', 'sumup', 'stripe', 'gocardless',
    
    # European Startups/Scale-ups
    'bolt', 'delivery', 'glovo', 'wolt', 'gorillas', 'getir',
    'flink', 'zapp', 'dija', 'jiffy', 'cajoo', 'gopuff',
    'contentful', 'celonis', 'uipath', 'personio', 'factorial',
    'holded', 'factorial', 'kenjo', 'folks', 'hibob',
    
    # SaaS/Productivity
    'notion', 'airtable', 'asana', 'trello', 'monday', 'clickup',
    'miro', 'mural', 'whimsical', 'lucidchart', 'figma', 'sketch',
    'canva', 'piktochart', 'visme', 'crello', 'designstripe',
    
    # Developer Tools
    'github', 'gitlab', 'bitbucket', 'jetbrains', 'atlassian',
    'postman', 'insomnia', 'paw', 'rapidapi', 'apiary',
    'vercel', 'netlify', 'render', 'railway', 'fly', 'heroku',
    
    # Marketing/Sales
    'hubspot', 'mailchimp', 'sendgrid', 'mailgun', 'postmark',
    'intercom', 'drift', 'zendesk', 'freshworks', 'zoho',
    'pipedrive', 'close', 'copper', 'nutshell', 'capsule',
    
    # E-commerce
    'shopify', 'wix', 'squarespace', 'webflow', 'wordpress',
    'magento', 'woocommerce', 'bigcommerce', 'prestashop',
    'etsy', 'depop', 'vinted', 'vestiaire', 'grailed',
    
    # Education/Learning
    'udemy', 'coursera', 'skillshare', 'pluralsight', 'datacamp',
    'codecademy', 'treehouse', 'udacity', 'edx', 'futurelearn',
    'duolingo', 'babbel', 'rosetta', 'busuu', 'memrise',
    
    # HR/Recruiting
    'workday', 'adp', 'bamboohr', 'namely', 'zenefits', 'gusto',
    'rippling', 'deel', 'remote', 'oyster', 'papaya', 'multiplier',
    'greenhouse', 'lever', 'ashby', 'jazz', 'breezy', 'workable',
    
    # Communication/Collaboration
    'slack', 'discord', 'telegram', 'signal', 'whatsapp', 'teams',
    'zoom', 'whereby', 'around', 'mmhmm', 'loom', 'descript',
    
    # Finance/Accounting
    'xero', 'quickbooks', 'freshbooks', 'wave', 'zoho',
    'sage', 'netsuite', 'dynamics', 'oracle', 'sap',
    
    # CRM/Customer Success
    'salesforce', 'dynamics', 'zoho', 'pipedrive', 'hubspot',
    'freshsales', 'copper', 'nutshell', 'insightly', 'nimble',
    'gainsight', 'totango', 'catalyst', 'planhat', 'vitally',
    
    # Analytics/Data
    'tableau', 'looker', 'powerbi', 'qlik', 'domo', 'sisense',
    'metabase', 'redash', 'superset', 'grafana', 'kibana',
    'amplitude', 'mixpanel', 'heap', 'segment', 'rudderstack',
    
    # Security/Infrastructure
    'cloudflare', 'akamai', 'fastly', 'imperva', 'fortinet',
    '1password', 'bitwarden', 'dashlane', 'lastpass', 'keeper',
    'okta', 'auth0', 'ping', 'onelogin', 'duo',
]


def test_recruitee_api(company_id):
    """Test if a company has Recruitee API."""
    url = f"https://{company_id}.recruitee.com/api/offers"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            job_count = len(data.get('offers', []))
            return True, job_count
        return False, 0
    except:
        return False, 0


def main():
    """Test all companies."""
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}COMPREHENSIVE RECRUITEE TEST - 150+ Companies{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")
    
    working = []
    failed = []
    
    for idx, company in enumerate(RECRUITEE_COMPANIES, 1):
        if company in EXISTING_RECRUITEE:
            continue
        
        success, job_count = test_recruitee_api(company)
        
        if success and job_count > 0:
            working.append((company, job_count))
            print(f"{GREEN}✓ [{idx:3}/{len(RECRUITEE_COMPANIES)}] WORKING{RESET} {company:25} → {job_count} jobs")
        else:
            failed.append(company)
            print(f"{RED}✗ [{idx:3}/{len(RECRUITEE_COMPANIES)}] FAILED{RESET}  {company:25}")
    
    # Summary
    print(f"\n{BLUE}{'='*70}{RESET}")
    print(f"{BLUE}RESULTS{RESET}")
    print(f"{BLUE}{'='*70}{RESET}")
    print(f"{GREEN}✓ Working: {len(working)}{RESET}")
    print(f"{RED}✗ Failed: {len(failed)}{RESET}")
    if working or failed:
        print(f"{YELLOW}Success Rate: {len(working)/(len(working)+len(failed))*100:.1f}%{RESET}")
    print(f"{BLUE}{'='*70}{RESET}\n")
    
    if working:
        working.sort(key=lambda x: x[1], reverse=True)
        
        print(f"{GREEN}NEW RECRUITEE COMPANIES:{RESET}\n")
        for company, count in working:
            print(f"  {company}:")
            print(f"    ats: recruitee")
            print(f"    identifier: {company}")
            print(f"    # {count} jobs\n")
        
        print(f"{YELLOW}📊 Total New Jobs: {sum(c[1] for c in working)}{RESET}")
        print(f"{YELLOW}🏢 New Companies: {len(working)}{RESET}\n")


if __name__ == "__main__":
    main()