"""LaTeX utilities."""
import re

def latex_to_text(latex_code):
    """Convert LaTeX to plain text.
    
    Args:
        latex_code: LaTeX source code
        
    Returns:
        Plain text with formatting removed
    """
    # Remove all \commands
    text = re.sub(r'\\[a-zA-Z]+(\{[^}]*\}|\[[^\]]*\])*', ' ', latex_code)
    
    # Remove special chars
    text = re.sub(r'[{}\\%$#&_^~]', ' ', text)
    
    # Clean whitespace
    text = ' '.join(text.split())
    
    return text