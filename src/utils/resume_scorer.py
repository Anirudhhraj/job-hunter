"""Resume scoring system using BERT and TF-IDF."""
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

class ResumeScorer:
    """Score resume against job description."""
    
    def __init__(self):
        """Initialize scoring models."""
        self.bert_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.skill_db = self._load_skill_database()
    
    def _load_skill_database(self):
        """Load skill database with synonyms."""
        return {
            'python': ['python', 'python3', 'py', 'pandas', 'numpy', 'scipy'],
            'sql': ['sql', 'mysql', 'postgresql', 'postgres', 'tsql'],
            'ml': ['machine learning', 'ml', 'deep learning', 'tensorflow', 'pytorch', 'keras'],
            'data_pipeline': ['data pipeline', 'etl', 'elt', 'data engineering'],
            'cloud': ['aws', 'azure', 'gcp', 'cloud computing'],
            'spark': ['spark', 'pyspark', 'apache spark'],
            'airflow': ['airflow', 'apache airflow', 'workflow orchestration'],
            'dbt': ['dbt', 'data build tool'],
            'tableau': ['tableau', 'data visualization', 'dashboards'],
            'api': ['api', 'rest api', 'restful', 'graphql'],
            'terraform': ['terraform', 'infrastructure as code', 'iac'],
            'docker': ['docker', 'container', 'containerization'],
            'kubernetes': ['kubernetes', 'k8s'],
            'git': ['git', 'github', 'gitlab', 'version control'],
        }
    
    def _extract_skills(self, text):
        """Extract skills with synonym matching."""
        text_lower = text.lower()
        found = set()
        
        for family, variations in self.skill_db.items():
            for variation in variations:
                if variation in text_lower:
                    found.add(family)
                    break
        
        return list(found)
    
    def _score_tfidf(self, resume, job_desc):
        """TF-IDF keyword density."""
        try:
            vectorizer = TfidfVectorizer(
                max_features=500,
                stop_words='english',
                ngram_range=(1, 2)
            )
            vectors = vectorizer.fit_transform([resume, job_desc])
            similarity = cosine_similarity(vectors[0:1], vectors[1:2])[0][0]
            return round(similarity * 100, 2)
        except:
            return 0
    
    def _score_bert(self, resume, job_desc):
        """BERT semantic similarity."""
        try:
            resume_emb = self.bert_model.encode(resume[:2000])
            job_emb = self.bert_model.encode(job_desc[:2000])
            similarity = cosine_similarity([resume_emb], [job_emb])[0][0]
            return round(similarity * 100, 2)
        except:
            return 0
    
    def _score_skills(self, resume, job_desc):
        """Skill overlap with synonyms."""
        resume_skills = set(self._extract_skills(resume))
        job_skills = set(self._extract_skills(job_desc))
        
        if not job_skills:
            return 50, [], []
        
        matched = resume_skills & job_skills
        missing = job_skills - resume_skills
        
        overlap = len(matched) / len(job_skills) * 100
        
        return round(overlap, 2), list(matched), list(missing)
    
    def score(self, resume_text, job_description):
        """
        Comprehensive scoring.
        
        Args:
            resume_text: Plain text resume
            job_description: Clean job description
            
        Returns:
            Dictionary with total score and breakdown
        """
        # Score components
        tfidf = self._score_tfidf(resume_text, job_description)
        bert = self._score_bert(resume_text, job_description)
        skills, matched, missing = self._score_skills(resume_text, job_description)
        
        # Weighted total (semantic-first)
        total = (
            bert * 0.35 +       # 35% - semantic understanding
            skills * 0.30 +     # 30% - skill matching
            tfidf * 0.20 +      # 20% - keyword density
            50 * 0.15           # 15% - assume average metrics/experience
        )
        
        return {
            'total': round(total, 2),
            'tfidf': tfidf,
            'bert': bert,
            'skills': skills,
            'matched_skills': matched,
            'missing_skills': missing
        }