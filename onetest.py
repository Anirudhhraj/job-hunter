"""Diagnose what data our APIs actually return vs what we need."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.models import SessionLocal, Job
from src.utils.description_fetcher import fetch_job_description
import re
from collections import Counter

def analyze_single_job(job):
    """Deep analysis of one job's available data."""
    
    print("\n" + "=" * 70)
    print(f"JOB ANALYSIS: {job.title} @ {job.company}")
    print("=" * 70)
    
    # What we have in database
    print("\n1. DATABASE FIELDS:")
    print(f"   Job ID: {job.job_id}")
    print(f"   Title: {job.title}")
    print(f"   Company: {job.company}")
    print(f"   Location: {job.location}")
    print(f"   ATS: {job.ats}")
    print(f"   URL: {job.url}")
    print(f"   Posted: {job.posted_at}")
    print(f"   Departments: {job.departments}")
    
    # Fetch full description
    print("\n2. FETCHING FULL DESCRIPTION:")
    description = fetch_job_description(job)
    
    if not description:
        print("   ✗ NO DESCRIPTION AVAILABLE")
        return None
    
    print(f"   ✓ Description fetched: {len(description)} chars")
    
    # Analyze description content
    print("\n3. DESCRIPTION CONTENT ANALYSIS:")
    
    # Check if HTML or plain text
    if '<' in description and '>' in description:
        print("   Format: HTML")
        
        # Count HTML tags
        tags = re.findall(r'<(\w+)', description)
        tag_counts = Counter(tags)
        print(f"   HTML tags found: {dict(tag_counts.most_common(5))}")
        
        # Extract text from HTML
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(description, 'html.parser')
        plain_text = soup.get_text(separator=' ', strip=True)
        
        print(f"   Plain text after HTML removal: {len(plain_text)} chars")
    else:
        print("   Format: Plain text")
        plain_text = description
    
    # Analyze structure
    print("\n4. DESCRIPTION STRUCTURE:")
    
    # Look for common sections
    sections_found = {}
    
    section_patterns = {
        'Requirements': r'(?:REQUIREMENTS?|QUALIFICATIONS?|WHAT WE.RE LOOKING FOR|YOU HAVE)',
        'Responsibilities': r'(?:RESPONSIBILITIES|WHAT YOU.LL DO|THE ROLE|YOUR IMPACT)',
        'About': r'(?:ABOUT US|ABOUT THE COMPANY|WHO WE ARE)',
        'Benefits': r'(?:BENEFITS|WHAT WE OFFER|PERKS)',
        'Experience': r'(?:EXPERIENCE|YEARS OF EXPERIENCE)',
        'Skills': r'(?:SKILLS|TECHNICAL REQUIREMENTS|TOOLS)',
    }
    
    for section_name, pattern in section_patterns.items():
        if re.search(pattern, plain_text, re.IGNORECASE):
            sections_found[section_name] = True
            print(f"   ✓ Has {section_name} section")
    
    if not sections_found:
        print("   ⚠ No clear sections detected")
    
    # Extract requirements section
    print("\n5. REQUIREMENTS EXTRACTION:")
    
    req_match = re.search(
        r'(?:REQUIREMENTS?|QUALIFICATIONS?|WHAT WE.RE LOOKING FOR)(.*?)(?:RESPONSIBILITIES|BENEFITS|ABOUT|$)',
        plain_text,
        re.DOTALL | re.IGNORECASE
    )
    
    if req_match:
        requirements = req_match.group(1).strip()
        print(f"   ✓ Requirements section found: {len(requirements)} chars")
        print(f"\n   Preview:")
        print(f"   {requirements[:300]}...")
    else:
        print("   ⚠ Requirements section NOT clearly marked")
        print("   Using first 500 chars as proxy:")
        print(f"   {plain_text[:500]}...")
        requirements = plain_text[:500]
    
    # Analyze technical content
    print("\n6. TECHNICAL CONTENT ANALYSIS:")
    
    # Extract skills mentioned
    tech_terms = {
        'Languages': ['Python', 'Java', 'SQL', 'JavaScript', 'C++', 'R', 'Scala'],
        'ML/Data': ['TensorFlow', 'PyTorch', 'Pandas', 'NumPy', 'Spark', 'Hadoop', 'Kafka'],
        'Cloud': ['AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes'],
        'Databases': ['PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'Cassandra'],
        'Tools': ['Git', 'Tableau', 'Power BI', 'Airflow', 'dbt'],
    }
    
    found_tech = {}
    for category, skills in tech_terms.items():
        found = [skill for skill in skills if skill.lower() in plain_text.lower()]
        if found:
            found_tech[category] = found
            print(f"   {category}: {', '.join(found)}")
    
    if not found_tech:
        print("   ⚠ No standard technical terms detected")
    
    # Extract experience requirements
    print("\n7. EXPERIENCE REQUIREMENTS:")
    
    exp_patterns = [
        r'(\d+)\+?\s*years?\s*of\s*experience',
        r'minimum\s*(\d+)\s*years?',
        r'at least\s*(\d+)\s*years?',
    ]
    
    found_exp_reqs = False
    for pattern in exp_patterns:
        matches = re.findall(pattern, plain_text, re.IGNORECASE)
        if matches:
            for years in matches:
                print(f"   Found: {years}+ years required")
                found_exp_reqs = True
    
    if not found_exp_reqs:
        print("   ✓ No explicit experience requirement (good for entry-level)")
    
    # Extract degree requirements
    print("\n8. EDUCATION REQUIREMENTS:")
    
    degree_patterns = [
        r'(Bachelor|BS|BA|Master|MS|MA|PhD|Doctorate)',
        r'degree in ([\w\s]+)',
    ]
    
    for pattern in degree_patterns:
        matches = re.findall(pattern, plain_text, re.IGNORECASE)
        if matches:
            print(f"   Required: {', '.join(matches[:3])}")
            break
    else:
        print("   ⚠ No clear degree requirement found")
    
    # Check for red flags
    print("\n9. RED FLAGS (deal breakers):")
    
    red_flags = {
        'Senior role': ['senior', 'staff', 'principal', 'lead'],
        'Too much experience': ['5+ years', '7+ years', '10+ years'],
        'Management': ['manage team', 'lead team', 'direct reports'],
        'Advanced degree': ['phd required', 'doctorate required'],
    }
    
    flags_found = []
    for flag_name, keywords in red_flags.items():
        for keyword in keywords:
            if keyword.lower() in plain_text.lower():
                flags_found.append(f"{flag_name}: '{keyword}'")
                break
    
    if flags_found:
        print("   ✗ FOUND:")
        for flag in flags_found:
            print(f"     - {flag}")
    else:
        print("   ✓ No red flags - job appears entry-level appropriate")
    
    # Summary
    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)
    
    quality_score = 0
    
    if description:
        quality_score += 30
        print("✓ Has description (30 pts)")
    
    if sections_found:
        quality_score += 20
        print(f"✓ Has structured sections (20 pts)")
    
    if found_tech:
        quality_score += 30
        print(f"✓ Has technical requirements (30 pts)")
    
    if not flags_found:
        quality_score += 20
        print(f"✓ Entry-level appropriate (20 pts)")
    
    print(f"\nData Quality Score: {quality_score}/100")
    
    if quality_score >= 80:
        print("VERDICT: Excellent data - can score accurately")
    elif quality_score >= 60:
        print("VERDICT: Good data - can score reasonably well")
    else:
        print("VERDICT: Poor data - scoring will be unreliable")
    
    return {
        'description_length': len(description),
        'has_sections': len(sections_found) > 0,
        'technical_terms': found_tech,
        'red_flags': flags_found,
        'quality_score': quality_score,
        'plain_text': plain_text
    }

def main():
    """Diagnose all jobs in database."""
    
    print("=" * 70)
    print("DIAGNOSTIC: WHAT DATA DO WE ACTUALLY HAVE?")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        # Get all data-related jobs
        jobs = db.query(Job).filter(
            Job.title.ilike('%data%')
        ).limit(8).all()
        
        if not jobs:
            print("\n✗ No jobs in database")
            return
        
        print(f"\nAnalyzing {len(jobs)} jobs...\n")
        
        all_analyses = []
        
        for job in jobs:
            analysis = analyze_single_job(job)
            if analysis:
                all_analyses.append({
                    'job': f"{job.title} @ {job.company}",
                    **analysis
                })
        
        # Overall summary
        print("\n" + "=" * 70)
        print("OVERALL DATA QUALITY ASSESSMENT")
        print("=" * 70)
        
        if all_analyses:
            avg_quality = sum(a['quality_score'] for a in all_analyses) / len(all_analyses)
            
            with_sections = sum(1 for a in all_analyses if a['has_sections'])
            with_tech = sum(1 for a in all_analyses if a['technical_terms'])
            with_red_flags = sum(1 for a in all_analyses if a['red_flags'])
            
            print(f"\nAverage data quality: {avg_quality:.1f}/100")
            print(f"Jobs with clear sections: {with_sections}/{len(all_analyses)}")
            print(f"Jobs with technical requirements: {with_tech}/{len(all_analyses)}")
            print(f"Jobs with red flags: {with_red_flags}/{len(all_analyses)}")
            
            print("\n" + "=" * 70)
            print("CONCLUSIONS:")
            print("=" * 70)
            
            if avg_quality >= 70:
                print("✓ API data is high quality - scoring will be accurate")
                print("✓ Descriptions have structure we can parse")
                print("✓ Can build reliable feedback loop")
            elif avg_quality >= 50:
                print("⚠ API data is moderate - scoring somewhat reliable")
                print("⚠ May need better extraction methods")
            else:
                print("✗ API data is poor - scoring unreliable")
                print("✗ Need to improve description fetching")
            
            print("\n" + "=" * 70)
            print("NEXT STEPS:")
            print("=" * 70)
            
            if avg_quality >= 60:
                print("1. Build improved scoring with synonym expansion")
                print("2. Test feedback loop with Gemini")
                print("3. Validate on real applications")
            else:
                print("1. Fix description fetching first")
                print("2. Verify APIs return complete data")
                print("3. Then proceed with scoring")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()