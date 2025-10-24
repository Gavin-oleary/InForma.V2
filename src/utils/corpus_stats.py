"""
Corpus Statistics Module
Computes observable facts about the document corpus without interpretation.
Used to inform discovery-mode scoring in interactive engagement.
"""

from typing import Dict, List, Any
from collections import Counter
import re
import logging

logger = logging.getLogger(__name__)


def compute_basic_stats(documents: List[Any]) -> Dict[str, Any]:
    """
    Compute observable facts about the corpus (no interpretation).
    
    Args:
        documents: List of Document objects
        
    Returns:
        Dictionary of observable statistics
    """
    
    stats = {
        'total_documents': len(documents),
        'file_extensions': count_extensions(documents),
        'filename_prefixes': extract_prefixes(documents),
        'filename_suffixes': extract_suffixes(documents),
        'structural_elements': compute_structural_elements(documents),
        'content_patterns': compute_content_patterns(documents)
    }
    
    logger.info(f"Computed basic stats for {len(documents)} documents")
    return stats


def count_extensions(documents: List[Any]) -> Dict[str, int]:
    """Count file extensions in corpus"""
    extensions = []
    
    for doc in documents:
        if hasattr(doc, 'file_path') and doc.file_path:
            ext = doc.file_path.suffix.lower() if hasattr(doc.file_path, 'suffix') else ''
            if ext:
                extensions.append(ext)
    
    return dict(Counter(extensions))


def extract_prefixes(documents: List[Any], max_length: int = 5) -> List[str]:
    """
    Extract common filename prefixes.
    
    Args:
        documents: List of documents
        max_length: Maximum prefix length to consider
        
    Returns:
        List of common prefixes (appearing 3+ times)
    """
    prefixes = []
    
    for doc in documents:
        if hasattr(doc, 'file_path') and doc.file_path:
            filename = doc.file_path.stem if hasattr(doc.file_path, 'stem') else str(doc.file_path)
            
            # Extract potential prefixes (letters, numbers, hyphens before first separator)
            match = re.match(r'^([A-Z0-9\-]+)[_\-\s]', filename)
            if match:
                prefix = match.group(1)
                if len(prefix) <= max_length:
                    prefixes.append(prefix)
    
    # Return prefixes appearing 3+ times
    prefix_counts = Counter(prefixes)
    common_prefixes = [p for p, count in prefix_counts.most_common(20) if count >= 3]
    
    return common_prefixes


def extract_suffixes(documents: List[Any]) -> List[str]:
    """
    Extract common filename suffixes (before extension).
    
    Returns:
        List of common suffixes (appearing 3+ times)
    """
    suffixes = []
    
    for doc in documents:
        if hasattr(doc, 'file_path') and doc.file_path:
            filename = doc.file_path.stem if hasattr(doc.file_path, 'stem') else str(doc.file_path)
            
            # Extract potential suffixes (revision markers, versions)
            # Examples: _v1, _Rev_A, _FINAL, _Draft
            match = re.search(r'[_\-\s](v\d+|rev[_\s]?[A-Z0-9]+|final|draft|approved)$', filename, re.IGNORECASE)
            if match:
                suffix = match.group(1)
                suffixes.append(suffix.lower())
    
    # Return suffixes appearing 3+ times
    suffix_counts = Counter(suffixes)
    common_suffixes = [s for s, count in suffix_counts.most_common(10) if count >= 3]
    
    return common_suffixes


def compute_structural_elements(documents: List[Any]) -> Dict[str, Any]:
    """
    Compute structural element statistics.
    
    Returns:
        Dictionary of structural statistics
    """
    has_sections = 0
    has_tables = 0
    word_counts = []
    section_counts = []
    
    for doc in documents:
        if not hasattr(doc, 'content') or not doc.content:
            continue
        
        content = doc.content
        
        # Check for sections (headers with numbering or bullet points)
        if re.search(r'(^|\n)\s*\d+\.\d+|^[#]{1,3}\s|\n[A-Z\s]+:\s*\n', content, re.MULTILINE):
            has_sections += 1
            # Count approximate sections
            sections = len(re.findall(r'(^|\n)\s*\d+\.\d+|^[#]{1,3}\s', content, re.MULTILINE))
            section_counts.append(sections)
        
        # Check for tables (pipe characters, multiple columns)
        if re.search(r'\|.*\|.*\|', content) or re.search(r'\t.*\t.*\t', content):
            has_tables += 1
        
        # Word count
        words = len(content.split())
        word_counts.append(words)
    
    return {
        'has_sections': has_sections,
        'has_tables': has_tables,
        'avg_word_count': sum(word_counts) / len(word_counts) if word_counts else 0,
        'avg_sections': sum(section_counts) / len(section_counts) if section_counts else 0,
        'docs_with_sections_pct': (has_sections / len(documents) * 100) if documents else 0,
        'docs_with_tables_pct': (has_tables / len(documents) * 100) if documents else 0
    }


def compute_content_patterns(documents: List[Any]) -> Dict[str, int]:
    """
    Compute content pattern frequencies.
    
    Returns:
        Dictionary of pattern counts
    """
    contains_revision_markers = 0
    contains_approval_keywords = 0
    contains_location_refs = 0
    
    # Common patterns
    revision_patterns = [
        r'\brev(?:ision)?[:\s]+[A-Z0-9]',
        r'\bversion[:\s]+\d+',
        r'\bv\d+\.\d+',
    ]
    
    approval_patterns = [
        r'\bapproved\b',
        r'\bauthorized\b',
        r'\bsigned\b',
        r'\bcertified\b',
    ]
    
    location_patterns = [
        r'\b(campus|facility|site|location|building)[:\s]',
        r'\b(north|south|east|west|central)\s+(campus|facility|site)',
    ]
    
    for doc in documents:
        if not hasattr(doc, 'content') or not doc.content:
            continue
        
        content = doc.content.lower()
        
        # Check revision markers
        if any(re.search(pattern, content, re.IGNORECASE) for pattern in revision_patterns):
            contains_revision_markers += 1
        
        # Check approval keywords
        if any(re.search(pattern, content, re.IGNORECASE) for pattern in approval_patterns):
            contains_approval_keywords += 1
        
        # Check location references
        if any(re.search(pattern, content, re.IGNORECASE) for pattern in location_patterns):
            contains_location_refs += 1
    
    return {
        'contains_revision_markers': contains_revision_markers,
        'contains_approval_keywords': contains_approval_keywords,
        'contains_location_refs': contains_location_refs,
        'revision_markers_pct': (contains_revision_markers / len(documents) * 100) if documents else 0,
        'approval_keywords_pct': (contains_approval_keywords / len(documents) * 100) if documents else 0,
        'location_refs_pct': (contains_location_refs / len(documents) * 100) if documents else 0
    }

