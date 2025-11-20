"""HTML cleaning utilities for job descriptions."""
from bs4 import BeautifulSoup
import html as html_lib

def clean_description(raw_description):
    """Clean HTML entities and tags from description.
    
    Args:
        raw_description: Raw description text with HTML
        
    Returns:
        Clean plain text
    """
    if not raw_description:
        return ''
    
    # Decode HTML entities (&lt; → <, &amp; → &)
    decoded = html_lib.unescape(raw_description)
    
    # Parse HTML
    soup = BeautifulSoup(decoded, 'html.parser')
    
    # Remove script and style tags
    for element in soup(['script', 'style']):
        element.decompose()
    
    # Extract text
    text = soup.get_text(separator=' ', strip=True)
    
    # Clean whitespace
    text = ' '.join(text.split())
    
    return text