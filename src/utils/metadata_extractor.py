"""
Metadata Extraction for PGPT Integration
Extracts enrichment metadata in format compatible with private-gpt
"""

import json
from typing import Dict, List, Optional
import logging
from dataclasses import asdict, is_dataclass
from datetime import datetime, date

logger = logging.getLogger(__name__)


def make_json_serializable(obj):
    """
    Convert objects to JSON-serializable format
    Handles dataclasses, custom objects, lists, dicts, datetime recursively
    """
    if obj is None:
        return None
    elif isinstance(obj, (str, int, float, bool)):
        return obj
    elif isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: make_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [make_json_serializable(item) for item in obj]
    elif is_dataclass(obj):
        # Recursively process the dict from asdict() to handle nested datetime objects
        return make_json_serializable(asdict(obj))
    elif hasattr(obj, '__dict__'):
        # Convert object to dict and recursively process
        return make_json_serializable({k: v for k, v in obj.__dict__.items() if not k.startswith('_')})
    else:
        # Fallback: convert to string
        return str(obj)


def extract_enrichment_metadata(doc) -> Dict:
    """
    Extract enrichment metadata from document in PGPT-compatible format
    
    Returns dict suitable for data_embeddings.metadata_ column
    
    Args:
        doc: Document object with attributes like filename, entities, etc.
    
    Returns:
        Dictionary with PGPT-compatible metadata
    """
    
    # Infer metadata from content if not already present
    inferred = _infer_metadata_from_content(doc)
    
    # Base metadata (PGPT-required fields)
    metadata = {
        'raw_document_title': doc.filename,
        'raw_document_type': getattr(doc, 'file_type', None) or inferred['file_type'] or 'unknown',  # File extension
        'doc_id': doc.id,
        'document_id': doc.id,
        'ref_doc_id': doc.id,
    }
    
    # Core enrichment fields (from user priority list)
    department = getattr(doc, 'department', None) or inferred['department']
    if department:
        metadata['department'] = department
    
    # Extract priority fields from entities
    process_category = None
    item_type = None
    location_campus = None
    
    entities_for_metadata = []
    
    if hasattr(doc, 'entities') and doc.entities:
        for entity in doc.entities:
            # Convert entity to dict if it's an object
            if not isinstance(entity, dict):
                entity = make_json_serializable(entity)
            
            if isinstance(entity, dict):
                entity_type = entity.get('type', '').lower()
                entity_text = entity.get('text', '')
                
                # Store for PGPT entities array
                entities_for_metadata.append({
                    'text': entity_text,
                    'label': entity_type.upper()
                })
                
                # Extract priority fields
                if entity_type == 'process_category' and not process_category:
                    process_category = entity_text
                elif entity_type == 'item_type' and not item_type:
                    item_type = entity_text
                elif entity_type in ['location', 'campus', 'facility'] and not location_campus:
                    location_campus = entity_text
    
    # Add extracted fields (fall back to inferred values)
    # Note: item_type should come from doc.doc_type (Form, Procedure, etc.)
    process_category = process_category or inferred['process_category']
    item_type = item_type or getattr(doc, 'doc_type', None) or inferred['document_type']  # Use doc.doc_type as item_type!
    location_campus = location_campus or inferred['location_campus']
    
    if process_category:
        metadata['process_category'] = process_category
    if item_type:
        metadata['item_type'] = item_type
    if location_campus:
        metadata['location_campus'] = location_campus
    
    # Add entities array (limit to 50 to avoid size issues)
    metadata['entities'] = entities_for_metadata[:50]
    
    # Add document type if available (or use inferred)
    doc_type = getattr(doc, 'doc_type', None) or inferred['document_type']
    if doc_type:
        metadata['document_type'] = doc_type
    
    # Add document subtype if available
    if hasattr(doc, 'doc_subtype') and doc.doc_subtype:
        metadata['document_subtype'] = doc.doc_subtype
    
    # Add revision if available (or use inferred)
    revision = getattr(doc, 'revision', None) or inferred['revision']
    if revision:
        metadata['revision'] = revision
    
    return metadata


def _infer_metadata_from_content(doc) -> Dict:
    """
    Infer metadata fields from document content and filename
    This handles cases where earlier phases didn't extract these fields
    """
    import re
    
    content = getattr(doc, 'content', '').lower() if hasattr(doc, 'content') else ''
    filename = getattr(doc, 'filename', '').lower()
    original_filename = getattr(doc, 'filename', '')  # Keep original case
    
    metadata = {
        'department': None,
        'process_category': None,
        'item_type': None,
        'location_campus': None,
        'file_type': None,  # File extension (docx, pdf, xlsx)
        'document_type': None,  # Document category (Form, Procedure, etc.)
        'status': None,
        'revision': None
    }
    
    # Extract actual file extension for file_type
    if original_filename:
        if original_filename.endswith('.docx'):
            metadata['file_type'] = 'docx'
        elif original_filename.endswith('.pdf'):
            metadata['file_type'] = 'pdf'
        elif original_filename.endswith('.xlsx'):
            metadata['file_type'] = 'xlsx'
        elif original_filename.endswith('.doc'):
            metadata['file_type'] = 'doc'
        elif original_filename.endswith('.xls'):
            metadata['file_type'] = 'xls'
    
    # Detect document_type (category) from filename and content
    if 'form' in filename or '-f' in filename or filename.startswith('f'):
        metadata['document_type'] = 'Form'
    elif 'procedure' in filename or '-p-' in filename or 'proc' in content[:1000]:
        metadata['document_type'] = 'Procedure'
    elif 'work instruction' in content[:2000] or 'wi-' in filename or 'instruction' in content[:1000]:
        metadata['document_type'] = 'Work Instruction'
    elif 'checklist' in filename or 'checklist' in content[:2000]:
        metadata['document_type'] = 'Checklist'
    elif 'manual' in filename or 'manual' in content[:1000]:
        metadata['document_type'] = 'Manual'
    elif 'specification' in content[:1000] or 'spec' in filename:
        metadata['document_type'] = 'Specification'
    
    # Detect locations/campus from filename first (more reliable), then content
    # Priority: Full names > Abbreviations, Filename > Content
    location_found = False
    
    # Check filename for location codes (e.g., "LC-", "MR-", "RM-")
    filename_location_patterns = [
        (r'^lc[-_]', 'Lake Charles'),
        (r'^mr[-_]', 'Middle River'),
        (r'^rm[-_]', 'Rolling Meadows'),
        (r'^wr[-_]', 'White River'),
        (r'^fw[-_]', 'Fort Worth'),
        (r'^pd[-_]', 'Palmdale')
    ]
    
    for pattern, location_name in filename_location_patterns:
        if re.search(pattern, filename):
            metadata['location_campus'] = location_name
            location_found = True
            break
    
    # If not found in filename, check content (prioritize full names)
    if not location_found:
        content_location_patterns = [
            (r'\b(lake\s+charles)\b', 'Lake Charles'),
            (r'\b(middle\s+river)\b', 'Middle River'),
            (r'\b(rolling\s+meadows)\b', 'Rolling Meadows'),
            (r'\b(white\s+river)\b', 'White River'),
            (r'\b(fort\s+worth)\b', 'Fort Worth'),
            (r'\b(palmdale)\b', 'Palmdale'),
            # Abbreviations (lower priority)
            (r'\blc\s+(site|facility|campus)\b', 'Lake Charles'),
            (r'\bmr\s+(site|facility|campus)\b', 'Middle River'),
            (r'\brm\s+(site|facility|campus)\b', 'Rolling Meadows'),
            (r'\bwr\s+(site|facility|campus)\b', 'White River'),
            (r'\bfw\s+(site|facility|campus)\b', 'Fort Worth'),
            (r'\bpd\s+(site|facility|campus)\b', 'Palmdale')
        ]
        
        for pattern, location_name in content_location_patterns:
            if re.search(pattern, content[:10000]):  # Expanded search area
                metadata['location_campus'] = location_name
                break
    
    # Detect department from content (more comprehensive)
    if 'quality' in content[:3000] or 'qa' in content[:1000] or 'mission assurance' in content[:2000]:
        metadata['department'] = 'Quality Management'
        metadata['process_category'] = 'Quality Management'
    elif 'safety' in content[:3000] or 'ehs' in content[:1000] or 'environmental health' in content[:2000]:
        metadata['department'] = 'Safety'
        metadata['process_category'] = 'Safety'
    elif 'human resources' in content[:3000] or 'hr' in content[:1000] or 'personnel' in content[:2000]:
        metadata['department'] = 'Human Resources'
        metadata['process_category'] = 'Human Resources'
    elif 'manufacturing' in content[:3000] or 'production' in content[:3000] or 'fabrication' in content[:2000]:
        metadata['department'] = 'Manufacturing'
        metadata['process_category'] = 'Manufacturing'
    elif 'engineering' in content[:3000] or 'design' in content[:2000]:
        metadata['department'] = 'Engineering'
        metadata['process_category'] = 'Engineering'
    elif 'logistics' in content[:3000]:
        metadata['department'] = 'Logistics'
        metadata['process_category'] = 'Logistics'
    
    # Extract revision - improved patterns to match Phase 03
    # Filename patterns: "REV C", "Rev: A", "Rev. B", "Rev_A", "_revA"
    rev_patterns = [
        r'\brev[\.:\s_-]+([a-z]|\d{1,2})\b',  # REV C, Rev: A, Rev. B, Rev_A, Rev-C
        r'_rev([a-z]|\d{1,2})\b',              # _revA
        r'\brevision[\.:\s_-]+([a-z]|\d{1,2})\b'  # Revision A, Revision: 1
    ]
    
    for pattern in rev_patterns:
        match = re.search(pattern, filename, re.I)
        if match:
            metadata['revision'] = match.group(1).upper()
            break
    
    # Try content if not found in filename
    if not metadata['revision']:
        rev_match = re.search(r'\brev(?:ision)?[\.:\s]+([a-z]|\d{1,2})\b', content[:3000], re.I)
        if rev_match:
            metadata['revision'] = rev_match.group(1).upper()
    
    # Detect status from content
    if 'draft' in content[:1000]:
        metadata['status'] = 'Draft'
    elif 'approved' in content[:2000]:
        metadata['status'] = 'Approved'
    elif 'obsolete' in content[:2000]:
        metadata['status'] = 'Obsolete'
    elif 'active' in content[:2000]:
        metadata['status'] = 'Active'
    
    return metadata


def extract_pipeline_enrichment_data(doc) -> Dict:
    """
    Extract full enrichment data for pipeline_enrichment table
    
    Returns detailed enrichment information for internal use
    
    Args:
        doc: Document object
    
    Returns:
        Dictionary with comprehensive enrichment data
    """
    
    # Infer metadata from content if not already present
    inferred = _infer_metadata_from_content(doc)
    
    # Calculate overall confidence from entities
    confidences = []
    if hasattr(doc, 'entities') and doc.entities:
        for entity in doc.entities:
            if isinstance(entity, dict) and 'confidence' in entity:
                confidences.append(entity.get('confidence', 0.5))
    
    overall_confidence = sum(confidences) / len(confidences) if confidences else 0.5
    
    # Track extraction methods
    extraction_methods = {}
    if hasattr(doc, 'entities') and doc.entities:
        for entity in doc.entities:
            if isinstance(entity, dict):
                entity_type = entity.get('type')
                source = entity.get('source', 'unknown')
                if entity_type:
                    if entity_type not in extraction_methods:
                        extraction_methods[entity_type] = []
                    if source not in extraction_methods[entity_type]:
                        extraction_methods[entity_type].append(source)
    
    # Extract fields from entities
    process_category = None
    item_type = None
    location_campus = None
    status = None
    
    if hasattr(doc, 'entities') and doc.entities:
        for entity in doc.entities:
            if isinstance(entity, dict):
                entity_type = entity.get('type', '').lower()
                entity_text = entity.get('text', '')
                
                if entity_type == 'process_category' and not process_category:
                    process_category = entity_text
                elif entity_type == 'item_type' and not item_type:
                    item_type = entity_text
                elif entity_type in ['location', 'campus', 'facility'] and not location_campus:
                    location_campus = entity_text
                elif entity_type == 'status' and not status:
                    status = entity_text
    
    # Fall back to inferred values if not found in entities
    # Note: item_type should come from doc.doc_type (Form, Procedure, etc.)
    process_category = process_category or inferred['process_category']
    item_type = item_type or getattr(doc, 'doc_type', None) or inferred['document_type']  # Use doc.doc_type as item_type!
    location_campus = location_campus or inferred['location_campus']
    status = status or inferred['status']
    
    # Build enrichment data (use inferred values as fallback)
    enrichment_data = {
        'doc_id': doc.id,
        'filename': doc.filename,
        'file_path': getattr(doc, 'path', None),
        'file_type': getattr(doc, 'file_type', None) or inferred['file_type'],  # File extension
        'department': getattr(doc, 'department', None) or inferred['department'],
        'document_type': getattr(doc, 'doc_type', None) or inferred['document_type'],  # Document category
        
        # Extracted from entities or inferred from content
        'process_category': process_category,
        'item_type': item_type,
        'location_campus': location_campus,
        'status': status,
        'priority': None,  # Reserved for future use (not currently extracted)
        'revision': getattr(doc, 'revision', None) or inferred['revision'],
        
        # Full entities as JSON string (convert to serializable format first)
        'entities': json.dumps(make_json_serializable(doc.entities)) if hasattr(doc, 'entities') and doc.entities else None,
        
        # References (convert to serializable format first)
        'doc_references': json.dumps(make_json_serializable(doc.references)) if hasattr(doc, 'references') and doc.references else None,
        
        # Relationships (if available)
        'relationships': None,  # Will be populated if available
        
        # Metadata
        'overall_confidence': overall_confidence,
        'extraction_methods': json.dumps(extraction_methods),
        'section_count': len(doc.sections) if hasattr(doc, 'sections') else 0,
        'entity_count': len(doc.entities) if hasattr(doc, 'entities') else 0,
        'content_length': len(doc.content) if hasattr(doc, 'content') else 0,
    }
    
    return enrichment_data


def format_for_llamaindex_textnode(
    chunk: Dict,
    metadata: Dict,
    doc_id: str,
    chunk_idx: int,
    total_chunks: int
) -> Dict:
    """
    Format chunk + metadata as LlamaIndex TextNode structure
    
    This creates the _node_content field for data_embeddings table
    
    Args:
        chunk: Dict with 'content', 'start_char', 'end_char', 'chunk_id'
        metadata: Metadata dict from extract_enrichment_metadata
        doc_id: Document identifier
        chunk_idx: Index of this chunk (0-based)
        total_chunks: Total number of chunks for this document
    
    Returns:
        Dict with 'metadata', 'node_content', 'node_id', 'node_type'
    """
    
    partition_id = f"{doc_id}_chunk_{chunk_idx:04d}_of_{total_chunks:04d}"
    
    # Create LlamaIndex TextNode structure
    textnode = {
        "id_": partition_id,
        "embedding": None,  # Will be filled by embedding service
        "metadata": metadata.copy(),
        "excluded_embed_metadata_keys": [
            'doc_id', 
            'document_id', 
            'ref_doc_id', 
            '_node_content'
        ],
        "excluded_llm_metadata_keys": [
            'doc_id',
            'document_id',
            'ref_doc_id',
            'raw_document_type'
        ],
        "relationships": {
            "1": {
                "node_id": doc_id,
                "node_type": None,
                "metadata": {},
                "hash": None,
                "class_name": "RelatedNodeInfo"
            }
        },
        "metadata_template": "{key}: {value}",
        "metadata_separator": "\n",
        "text": chunk['content'],
        "mimetype": "text/plain",
        "start_char_idx": chunk.get('start_char'),
        "end_char_idx": chunk.get('end_char'),
        "metadata_seperator": "\n",
        "text_template": "{metadata_str}\n\n{content}",
        "class_name": "TextNode"
    }
    
    # Add partition-specific metadata
    chunk_metadata = metadata.copy()
    chunk_metadata['partition_id'] = partition_id
    chunk_metadata['start_char_partition'] = chunk.get('start_char', 0)
    chunk_metadata['end_char_partition'] = chunk.get('end_char', len(chunk['content']))
    chunk_metadata['chunking_strategy'] = 'adaptive_sentence_boundary'
    
    # Update the textnode metadata
    textnode['metadata'] = chunk_metadata
    
    return {
        'metadata': chunk_metadata,
        'node_content': json.dumps(textnode),
        'node_id': partition_id,
        'node_type': 'TextNode'
    }


def extract_metadata_for_chunk(doc, chunk_metadata: Dict) -> Dict:
    """
    Combine document-level and chunk-level metadata
    
    Args:
        doc: Document object
        chunk_metadata: Metadata specific to this chunk
    
    Returns:
        Combined metadata dict
    """
    
    # Start with document-level metadata
    metadata = extract_enrichment_metadata(doc)
    
    # Add chunk-specific metadata
    metadata.update(chunk_metadata)
    
    return metadata


def validate_metadata(metadata: Dict) -> bool:
    """
    Validate that metadata has required fields for PGPT
    
    Args:
        metadata: Metadata dictionary
    
    Returns:
        True if valid, False otherwise
    """
    
    required_fields = ['raw_document_title', 'raw_document_type', 'doc_id']
    
    for field in required_fields:
        if field not in metadata:
            logger.warning(f"Missing required metadata field: {field}")
            return False
    
    return True


def enrich_metadata_with_page_info(metadata: Dict, page_numbers: List[int]) -> Dict:
    """
    Add page number information to metadata
    
    Args:
        metadata: Existing metadata dict
        page_numbers: List of page numbers for this chunk
    
    Returns:
        Updated metadata dict
    """
    
    if page_numbers:
        metadata['page_numbers'] = page_numbers
    
    return metadata


def sanitize_metadata_for_embedding(metadata: Dict) -> Dict:
    """
    Remove fields that shouldn't be included in embeddings
    
    Args:
        metadata: Original metadata dict
    
    Returns:
        Sanitized metadata dict
    """
    
    # Fields to exclude from embeddings
    exclude_from_embedding = [
        'doc_id',
        'document_id',
        'ref_doc_id',
        'partition_id',
        '_node_content'
    ]
    
    sanitized = {k: v for k, v in metadata.items() if k not in exclude_from_embedding}
    
    return sanitized

