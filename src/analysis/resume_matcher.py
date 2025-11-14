"""Resume matching using TF-IDF and cosine similarity."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import PyPDF2
from pathlib import Path
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ResumeMatcher:
    """Match job descriptions against resume using TF-IDF."""
    
    def __init__(self, resume_path):
        """
        Initialize matcher with resume.
        
        Args:
            resume_path: Path to PDF resume file
        """
        self.resume_text = None
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=500,  # Top 500 most important words
            ngram_range=(1, 2)  # Single words and 2-word phrases
        )
        self.resume_vector = None
        
        self.load_resume(resume_path)
    
    def load_resume(self, resume_path):
        """Extract text from PDF resume."""
        try:
            with open(resume_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
            
            self.resume_text = text.lower()
            
            # Fit vectorizer on resume
            self.resume_vector = self.vectorizer.fit_transform([self.resume_text])
            
            logger.info(f"Resume loaded successfully ({len(text)} characters)")
            
        except Exception as e:
            logger.error(f"Failed to load resume: {e}")
            raise
    
    def calculate_match(self, job_description):
        """
        Calculate match score between resume and job description.
        
        Args:
            job_description: Job description text
            
        Returns:
            Match score 0-100, or None if calculation fails
        """
        if not self.resume_text or not job_description:
            return None
        
        try:
            # Transform job description using same vectorizer
            job_vector = self.vectorizer.transform([job_description.lower()])
            
            # Calculate cosine similarity
            similarity = cosine_similarity(self.resume_vector, job_vector)[0][0]
            
            # Convert to percentage
            score = round(similarity * 100, 2)
            
            return score
            
        except Exception as e:
            logger.error(f"Failed to calculate match score: {e}")
            return None