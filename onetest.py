"""Exhaustive search for tech companies on existing ATS platforms."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

# Comprehensive tech company list to test
TECH_COMPANIES = [
    # FAANG + Big Tech
    'google', 'meta', 'facebook', 'amazon', 'microsoft', 'apple', 'netflix', 'tesla',
    
    # Top Unicorns
    'bytedance', 'spacex', 'shein', 'canva', 'checkout', 'databricks', 'revolut',
    'klarna', 'nubank', 'fanatics', 'discord', 'chime', 'miro', 'notion',
    
    # AI/ML Leaders
    'openai', 'anthropic', 'deepmind', 'cohere', 'huggingface', 'stability', 'adept',
    'character', 'midjourney', 'runwayml', 'jasper', 'copy', 'writesonic',
    
    # Fintech
    'stripe', 'plaid', 'brex', 'ramp', 'mercury', 'rippling', 'gusto', 'deel',
    'remote', 'pilot', 'vanta', 'drata', 'secureframe', 'oneschema',
    
    # Data/Infrastructure
    'snowflake', 'confluent', 'fivetran', 'airbyte', 'dbt', 'census', 'hightouch',
    'rudderstack', 'segment', 'mparticle', 'amplitude', 'mixpanel', 'heap',
    
    # Developer Tools
    'github', 'gitlab', 'vercel', 'netlify', 'render', 'railway', 'fly', 'modal',
    'replicate', 'huggingface', 'weights-biases', 'comet', 'neptune',
    
    # Cloud/DevOps
    'cloudflare', 'datadog', 'newrelic', 'splunk', 'elastic', 'mongodb', 'redis',
    'cockroachdb', 'planetscale', 'neon', 'supabase', 'convex', 'edgedb',
    
    # Security/Privacy
    'crowdstrike', 'okta', 'auth0', 'clerk', 'descope', 'stytch', 'workos',
    'snyk', 'semgrep', 'socket', 'chainguard', 'wiz', 'orca', 'lacework',
    
    # Productivity/Collaboration
    'slack', 'zoom', 'airtable', 'coda', 'asana', 'linear', 'height', 'clickup',
    'notion', 'roam', 'obsidian', 'craft', 'reflect', 'mem',
    
    # Design/Creative
    'figma', 'canva', 'miro', 'invision', 'framer', 'webflow', 'bubble', 'retool',
    'internal', 'airplane', 'superblocks', 'tooljet',
    
    # E-commerce/Marketplaces
    'shopify', 'faire', 'ankorstore', 'mercari', 'poshmark', 'depop', 'grailed',
    'stockx', 'goat', 'whatnot', 'tiktokshop',
    
    # Crypto/Web3
    'coinbase', 'binance', 'kraken', 'gemini', 'ftx', 'bitgo', 'fireblocks',
    'alchemy', 'quicknode', 'infura', 'chainlink', 'uniswap', 'aave', 'compound',
    
    # Gaming
    'roblox', 'epic', 'unity', 'playfab', 'gearbox', 'riot', 'blizzard',
    'supercell', 'niantic', 'scopely', 'zynga', 'playtika',
    
    # Social/Consumer
    'reddit', 'pinterest', 'snap', 'bumble', 'hinge', 'calm', 'headspace',
    'duolingo', 'babbel', 'coursera', 'udemy', 'masterclass',
    
    # Delivery/Transportation
    'doordash', 'ubereats', 'instacart', 'gopuff', 'getir', 'gorillas', 'flink',
    'lyft', 'uber', 'bird', 'lime', 'spin', 'voi',
    
    # Healthcare/Biotech
    'oscar', 'devoted', 'cityblock', 'ro', 'hims', 'cerebral', 'headway',
    'spring-health', 'modern-health', 'ginger', 'lyra', 'talkspace',
    
    # Real Estate/Prop Tech
    'opendoor', 'offerpad', 'redfin', 'compass', 'zillow', 'trulia', 'apartments',
    
    # Climate/Energy
    'watershed', 'persefoni', 'patch', 'wren', 'climeworks', 'carbon-direct',
    
    # Hardware/Robotics
    'anduril', 'skydio', 'zipline', 'nuro', 'cruise', 'waymo', 'aurora', 'zoox',
]

def test_greenhouse(company):
    """Test if company has Greenhouse board."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json().get('jobs', [])
            return ('greenhouse', company, len(jobs))
    except:
        pass
    return None

def test_ashby(company):
    """Test if company has Ashby board."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json().get('jobs', [])
            return ('ashby', company, len(jobs))
    except:
        pass
    return None

def test_lever(company):
    """Test if company has Lever board."""
    url = f"https://api.lever.co/v0/postings/{company}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json() if isinstance(response.json(), list) else []
            return ('lever', company, len(jobs))
    except:
        pass
    return None

def test_smartrecruiters(company):
    """Test if company has SmartRecruiters board."""
    url = f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json().get('content', [])
            return ('smartrecruiters', company, len(jobs))
    except:
        pass
    return None

def test_recruitee(company):
    """Test if company has Recruitee board."""
    url = f"https://{company}.recruitee.com/api/offers"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json().get('offers', [])
            return ('recruitee', company, len(jobs))
    except:
        pass
    return None

def test_workable(company):
    """Test if company has Workable board."""
    url = f"https://apply.workable.com/api/v1/widget/accounts/{company}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            jobs = response.json().get('jobs', [])
            return ('workable', company, len(jobs))
    except:
        pass
    return None

def test_single_company(company):
    """Test company across all ATS platforms."""
    
    # Test all platforms
    for test_func in [test_greenhouse, test_ashby, test_lever, test_smartrecruiters, test_recruitee, test_workable]:
        result = test_func(company)
        if result:
            return result
    
    return None

def main():
    """Discover new companies."""
    
    print("=" * 70)
    print(f"DISCOVERING TECH COMPANIES ACROSS ALL ATS PLATFORMS")
    print(f"Testing {len(TECH_COMPANIES)} companies...")
    print("=" * 70)
    print("\nThis will take 3-5 minutes...\n")
    
    discoveries = []
    
    # Test in parallel
    with ThreadPoolExecutor(max_workers=30) as executor:
        future_to_company = {
            executor.submit(test_single_company, company): company 
            for company in TECH_COMPANIES
        }
        
        completed = 0
        for future in as_completed(future_to_company):
            company = future_to_company[future]
            result = future.result()
            completed += 1
            
            if result:
                ats, identifier, job_count = result
                if job_count > 0:
                    discoveries.append((ats, identifier, job_count))
                    print(f"[{completed}/{len(TECH_COMPANIES)}] FOUND: {identifier} ({ats}) - {job_count} jobs")
            
            if completed % 20 == 0:
                print(f"  ... {completed}/{len(TECH_COMPANIES)} tested")
    
    # Sort by job count
    discoveries.sort(key=lambda x: x[2], reverse=True)
    
    print("\n" + "=" * 70)
    print(f"DISCOVERIES: {len(discoveries)} companies found")
    print("=" * 70)
    
    # Group by ATS
    by_ats = {}
    for ats, identifier, job_count in discoveries:
        if ats not in by_ats:
            by_ats[ats] = []
        by_ats[ats].append((identifier, job_count))
    
    # Print by ATS
    for ats in ['greenhouse', 'ashby', 'lever', 'smartrecruiters', 'recruitee', 'workable']:
        if ats in by_ats:
            companies = by_ats[ats]
            total_jobs = sum(c[1] for c in companies)
            
            print(f"\n{ats.upper()}: {len(companies)} companies, {total_jobs} total jobs")
            print("-" * 70)
            
            for identifier, job_count in companies:
                print(f"  {identifier}: {job_count} jobs")
    
    # Save to YAML format
    print("\n" + "=" * 70)
    print("YAML FORMAT (add to companies.yaml)")
    print("=" * 70)
    
    for ats, identifier, job_count in discoveries[:50]:  # Top 50
        print(f"""  {identifier}:
    ats: {ats}
    identifier: {identifier}  # {job_count} jobs
""")

if __name__ == "__main__":
    main()