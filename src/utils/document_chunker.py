"""
Document Chunking with Sentence Boundary Awareness
Optimized for RAG retrieval with 1000 char chunks, 200 overlap
"""

from typing import List, Dict, Optional
import re
import logging

logger = logging.getLogger(__name__)


class AdaptiveDocumentChunker:
    """
    Chunk documents adaptively with sentence boundary awareness
    
    Uses 1000 char target with 200 char overlap, but adjusts to
    sentence boundaries to maintain semantic coherence
    """
    
    def __init__(self, target_size: int = 1000, overlap: int = 200):
        """
        Args:
            target_size: Target chunk size in characters (default: 1000)
            overlap: Overlap between chunks (default: 200)
        """
        self.target_size = target_size
        self.overlap = overlap
        
        # Sentence markers in order of preference
        self.sentence_markers = [
            '.\n\n',  # End of paragraph
            '. ',     # End of sentence
            '! ',     # Exclamation
            '? ',     # Question
            ';\n',    # Semicolon with newline
            '\n\n',   # Paragraph break
        ]
        
        # Search window for finding sentence boundaries
        self.search_window = 200
    
    def chunk_document(self, content: str, doc_id: str = None) -> List[Dict[str, any]]:
        """
        Chunk document with sentence boundary awareness
        
        Args:
            content: Document text content
            doc_id: Optional document ID for chunk naming
            
        Returns:
            List of chunk dicts with content, start_char, end_char, chunk_id
        """
        
        if not content or len(content.strip()) == 0:
            logger.warning(f"Empty content for doc_id: {doc_id}")
            return []
        
        chunks = []
        start = 0
        chunk_num = 0
        content_length = len(content)
        
        while start < content_length:
            # Calculate initial end position
            end = start + self.target_size
            
            # If not at document end, find sentence boundary
            if end < content_length:
                end = self._find_sentence_boundary(content, end)
            else:
                end = content_length
            
            # Extract chunk
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunk_id = f"{doc_id}_chunk_{chunk_num:04d}" if doc_id else f"chunk_{chunk_num:04d}"
                
                chunks.append({
                    'chunk_id': chunk_id,
                    'content': chunk_content,
                    'start_char': start,
                    'end_char': end,
                    'length': len(chunk_content)
                })
                
                chunk_num += 1
            
            # Move start position (with overlap)
            start += (self.target_size - self.overlap)
            
            # Ensure we make progress even if chunk is very small
            if start >= end:
                start = end
        
        logger.info(f"Chunked document {doc_id}: {len(chunks)} chunks")
        return chunks
    
    def _find_sentence_boundary(self, text: str, target_pos: int) -> int:
        """
        Find nearest sentence boundary after target position
        
        Looks within search_window chars of target for sentence end markers
        
        Args:
            text: Full text content
            target_pos: Target position to start looking
        
        Returns:
            Position of sentence boundary
        """
        
        # Search window after target position
        search_start = target_pos
        search_end = min(target_pos + self.search_window, len(text))
        
        # Look for sentence markers in order of preference
        best_pos = target_pos
        best_dist = float('inf')
        
        for marker in self.sentence_markers:
            pos = text.find(marker, search_start, search_end)
            if pos != -1:
                dist = pos - target_pos
                if dist < best_dist:
                    best_dist = dist
                    best_pos = pos + len(marker)
        
        # If no marker found, try to at least break at whitespace
        if best_pos == target_pos and search_end > target_pos:
            # Look for whitespace
            for i in range(search_end - 1, search_start, -1):
                if text[i].isspace():
                    best_pos = i + 1
                    break
        
        return best_pos
    
    def chunk_by_sections(self, document) -> List[Dict[str, any]]:
        """
        Chunk by document sections for structured documents
        
        Args:
            document: Document object with sections attribute
            
        Returns:
            List of chunks, respecting section boundaries
        """
        
        chunks = []
        
        if not hasattr(document, 'sections') or not document.sections:
            logger.warning(f"Document {document.id} has no sections, using standard chunking")
            return self.chunk_document(document.content, document.id)
        
        for section in document.sections:
            section_content = section.get('content', '') if isinstance(section, dict) else getattr(section, 'content', '')
            section_title = section.get('title', '') if isinstance(section, dict) else getattr(section, 'title', '')
            
            if not section_content:
                continue
            
            # If section is small enough, use as single chunk
            if len(section_content) <= self.target_size * 1.5:
                chunk_id = f"section_{self._sanitize_section_name(section_title)}"
                
                chunks.append({
                    'chunk_id': chunk_id,
                    'content': section_content,
                    'start_char': 0,
                    'end_char': len(section_content),
                    'section_title': section_title,
                    'section_number': section.get('number') if isinstance(section, dict) else getattr(section, 'number', None)
                })
            else:
                # Split large section using adaptive chunking
                section_chunks = self.chunk_document(
                    section_content,
                    doc_id=f"section_{self._sanitize_section_name(section_title)}"
                )
                
                # Add section metadata to each chunk
                for chunk in section_chunks:
                    chunk['section_title'] = section_title
                    chunk['section_number'] = section.get('number') if isinstance(section, dict) else getattr(section, 'number', None)
                
                chunks.extend(section_chunks)
        
        logger.info(f"Chunked document by sections: {len(chunks)} chunks")
        return chunks
    
    def _sanitize_section_name(self, name: str) -> str:
        """Sanitize section name for use in chunk ID"""
        
        # Replace spaces and special chars with underscores
        sanitized = re.sub(r'[^\w\s-]', '', name)
        sanitized = re.sub(r'[\s-]+', '_', sanitized)
        
        # Limit length
        return sanitized[:50]
    
    def chunk_with_metadata(self, 
                           content: str,
                           doc_id: str,
                           metadata: Dict = None) -> List[Dict]:
        """
        Chunk document and attach metadata to each chunk
        
        Args:
            content: Document content
            doc_id: Document identifier
            metadata: Base metadata to attach to all chunks
        
        Returns:
            List of chunks with metadata
        """
        
        chunks = self.chunk_document(content, doc_id)
        
        if metadata:
            for chunk in chunks:
                chunk['metadata'] = metadata.copy()
        
        return chunks
    
    def get_chunk_statistics(self, chunks: List[Dict]) -> Dict:
        """
        Calculate statistics about chunks
        
        Args:
            chunks: List of chunk dicts
        
        Returns:
            Dict with statistics
        """
        
        if not chunks:
            return {
                'total_chunks': 0,
                'avg_length': 0,
                'min_length': 0,
                'max_length': 0,
                'total_chars': 0
            }
        
        lengths = [chunk['length'] for chunk in chunks]
        
        return {
            'total_chunks': len(chunks),
            'avg_length': sum(lengths) / len(lengths),
            'min_length': min(lengths),
            'max_length': max(lengths),
            'total_chars': sum(lengths)
        }


class FixedSizeChunker:
    """
    Simple fixed-size chunker without sentence boundary awareness
    Useful for comparison or when semantic coherence is less important
    """
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        """
        Args:
            chunk_size: Fixed chunk size in characters
            overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_document(self, content: str, doc_id: str = None) -> List[Dict]:
        """
        Chunk document into fixed-size chunks
        
        Args:
            content: Document content
            doc_id: Optional document ID
        
        Returns:
            List of chunks
        """
        
        if not content:
            return []
        
        chunks = []
        start = 0
        chunk_num = 0
        
        while start < len(content):
            end = start + self.chunk_size
            chunk_content = content[start:end]
            
            if chunk_content.strip():
                chunk_id = f"{doc_id}_chunk_{chunk_num:04d}" if doc_id else f"chunk_{chunk_num:04d}"
                
                chunks.append({
                    'chunk_id': chunk_id,
                    'content': chunk_content.strip(),
                    'start_char': start,
                    'end_char': end,
                    'length': len(chunk_content.strip())
                })
                
                chunk_num += 1
            
            start += self.chunk_size - self.overlap
        
        return chunks


def create_chunker(strategy: str = 'adaptive', **kwargs) -> AdaptiveDocumentChunker:
    """
    Factory function to create chunker based on strategy
    
    Args:
        strategy: 'adaptive', 'fixed', or 'section'
        **kwargs: Arguments to pass to chunker constructor
    
    Returns:
        Chunker instance
    """
    
    if strategy == 'fixed':
        return FixedSizeChunker(**kwargs)
    elif strategy in ['adaptive', 'section']:
        return AdaptiveDocumentChunker(**kwargs)
    else:
        logger.warning(f"Unknown strategy '{strategy}', using adaptive")
        return AdaptiveDocumentChunker(**kwargs)


# Example usage
if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Sample document
    sample_text = """
    This is the first paragraph of our document. It contains multiple sentences.
    Each sentence provides important information. We want to maintain context.
    
    This is the second paragraph. It discusses a different topic. Breaking in the
    middle of a paragraph would lose context. That's why we use sentence boundaries.
    
    The third paragraph is quite long and might need to be split. However, we want
    to split at natural boundaries like sentence endings. This ensures that each
    chunk maintains semantic coherence and provides useful context for retrieval.
    """
    
    # Create chunker
    chunker = AdaptiveDocumentChunker(target_size=100, overlap=20)
    
    # Chunk document
    chunks = chunker.chunk_document(sample_text, doc_id="DOC-001")
    
    # Display results
    print(f"Created {len(chunks)} chunks:\n")
    for i, chunk in enumerate(chunks, 1):
        print(f"Chunk {i}:")
        print(f"  ID: {chunk['chunk_id']}")
        print(f"  Length: {chunk['length']} chars")
        print(f"  Position: {chunk['start_char']}-{chunk['end_char']}")
        print(f"  Content: {chunk['content'][:80]}...")
        print()
    
    # Show statistics
    stats = chunker.get_chunk_statistics(chunks)
    print(f"Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

