"""Helper to load and manage company configurations."""
import yaml
from pathlib import Path
from typing import Dict, List
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def load_companies() -> Dict[str, Dict]:
    """
    Load companies from YAML configuration file.
    
    Returns:
        Dictionary of company configurations
    """
    config_path = Path(__file__).parent / "companies.yaml"
    
    try:
        with open(config_path, 'r') as f:
            data = yaml.safe_load(f)
            companies = data.get('companies', {})
            logger.info(f"Loaded {len(companies)} companies from configuration")
            return companies
    except Exception as e:
        logger.error(f"Failed to load companies configuration: {e}")
        return {}


def get_companies_by_ats(ats_name: str) -> List[Dict]:
    """
    Get all companies using a specific ATS.
    
    Args:
        ats_name: Name of the ATS (greenhouse, lever, etc.)
        
    Returns:
        List of company configurations
    """
    all_companies = load_companies()
    filtered = []
    
    for name, config in all_companies.items():
        if config.get('ats') == ats_name:
            filtered.append({
                'name': name,
                **config
            })
    
    return filtered