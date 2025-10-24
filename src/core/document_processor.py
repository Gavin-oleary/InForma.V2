"""
Distributed Document Analysis System
Analyzes multiple documents without a central governing document
Builds comprehensive knowledge graph with automatic relationship discovery
Uses PostgreSQL + pgvector for semantic search
"""

import os
import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any
from dataclasses import dataclass, field
from collections import defaultdict
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)

# Required imports (install via pip)
# pip install anthropic openai pypdf python-docx openpyxl neo4j pandas
# pip install psycopg2-binary pgvector sentence-transformers asyncpg


@dataclass
class Document:
    """Represents a single document in the collection"""
    id: str
    path: str
    filename: str
    file_type: str
    content: str
    metadata: Dict[str, Any]
    sections: List[Dict] = field(default_factory=list)
    entities: List[Dict] = field(default_factory=list)
    # Domain-specific attributes
    department: str = None
    doc_type: str = None
    doc_subtype: str = None
    doc_number: str = None
    revision: str = None
    references: List[str] = field(default_factory=list)
    embedding: np.ndarray = None


@dataclass
class DocumentRelationship:
    """Represents a relationship between two documents"""
    source_id: str
    target_id: str
    relationship_type: str
    confidence: float
    evidence: List[str]
    metadata: Dict = field(default_factory=dict)


class DistributedDocumentAnalyzer:
    """
    Main orchestrator for distributed document analysis
    Handles document discovery, analysis, and knowledge graph construction
    """
    
    def __init__(self, 
                 source_directory: str,
                 llm_provider: str = "claude",
                 neo4j_uri: str = "bolt://localhost:7687",
                 neo4j_auth: Tuple[str, str] = ("neo4j", "password"),
                 neo4j_database: str = "neo4j",
                 pgvector_config: Dict = None):
        
        self.source_directory = Path(source_directory)
        self.llm_provider = llm_provider
        self.neo4j_uri = neo4j_uri
        self.neo4j_auth = neo4j_auth
        self.neo4j_database = neo4j_database
        
        # PostgreSQL + pgvector configuration
        self.pgvector_config = pgvector_config or {
            'host': 'localhost',
            'port': 5432,
            'database': 'document_analysis',
            'user': 'postgres',
            'password': 'password'
        }
        self.vector_service = None
        
        # Collections
        self.documents: Dict[str, Document] = {}
        self.relationships: List[DocumentRelationship] = []
        self.entity_index: Dict[str, List[str]] = defaultdict(list)
        self.cross_references: Dict[str, Set[str]] = defaultdict(set)
        
        # Analysis results
        self.corpus_understanding: Dict = {}
        self.document_clusters: Dict[str, List[str]] = {}
        self.interaction_matrix: np.ndarray = None
        
    async def run_full_analysis(self):
        """Execute complete analysis pipeline"""
        
        print("=" * 80)
        print("DISTRIBUTED DOCUMENT ANALYSIS SYSTEM")
        print("=" * 80)
        print(f"Source Directory: {self.source_directory}")
        print(f"Vector DB: PostgreSQL + pgvector")
        print(f"Graph DB: Neo4j")
        print(f"Timestamp: {datetime.now().isoformat()}")
        print()
        
        # Initialize pgvector service
        print("Initializing PostgreSQL + pgvector...")
        from pgvector_service import PgVectorService
        self.vector_service = PgVectorService(**self.pgvector_config)
        await self.vector_service.initialize()
        print("✓ Vector database initialized")
        print()
        
        # Phase 1: Document Discovery
        print("Phase 1: Document Discovery & Ingestion")
        print("-" * 80)
        await self.discover_and_ingest_documents()
        print(f"✓ Discovered {len(self.documents)} documents")
        print()
        
        # Phase 2: Generate and Store Embeddings
        print("Phase 2: Generate Document Embeddings")
        print("-" * 80)
        await self.generate_and_store_embeddings()
        print("✓ Embeddings generated and stored in PostgreSQL")
        print()
        
        # Phase 3: Corpus-Wide Analysis
        print("Phase 3: Corpus-Wide Analysis")
        print("-" * 80)
        await self.analyze_corpus()
        print("✓ Completed corpus understanding")
        print()
        
        # Phase 4: Entity Extraction & Resolution
        print("Phase 4: Entity Extraction & Resolution")
        print("-" * 80)
        await self.extract_and_resolve_entities()
        print(f"✓ Extracted and resolved {len(self.entity_index)} unique entities")
        print()
        
        # Phase 5: Relationship Discovery (now includes semantic similarity)
        print("Phase 5: Cross-Document Relationship Discovery")
        print("-" * 80)
        await self.discover_relationships()
        print(f"✓ Discovered {len(self.relationships)} relationships")
        print()
        
        # Phase 6: Build Interaction Matrix
        print("Phase 6: Building Document Interaction Matrix")
        print("-" * 80)
        self.build_interaction_matrix()
        print("✓ Interaction matrix constructed")
        print()
        
        # Phase 7: Clustering & Hierarchy Detection
        print("Phase 7: Document Clustering & Hierarchy Detection")
        print("-" * 80)
        await self.detect_clusters_and_hierarchies()
        print(f"✓ Identified {len(self.document_clusters)} clusters")
        print()
        
        # Phase 8: Knowledge Graph Construction
        print("Phase 8: Neo4j Knowledge Graph Construction")
        print("-" * 80)
        await self.build_knowledge_graph()
        print("✓ Knowledge graph populated")
        print()
        
        # Phase 9: Generate Reports
        print("Phase 9: Generating Analysis Reports")
        print("-" * 80)
        await self.generate_reports()
        print("✓ Reports generated")
        print()
        
        # Display vector DB statistics
        stats = await self.vector_service.get_statistics()
        print(f"\nVector Database Statistics:")
        print(f"  Total Embeddings: {stats['total_embeddings']}")
        print(f"  Total Documents: {stats['total_documents']}")
        print(f"  Table Size: {stats['table_size']}")
        print()
        
        print("=" * 80)
        print("ANALYSIS COMPLETE")
        print("=" * 80)
        
        return self.generate_summary()
    
    async def generate_and_store_embeddings(self):
        """Generate embeddings for all documents and store in pgvector"""
        
        from pgvector_service import DocumentChunker
        
        for doc_id, doc in self.documents.items():
            # Chunk the document
            chunks = DocumentChunker.chunk_document(
                content=doc.content,
                chunk_size=1000,
                overlap=200
            )
            
            # Store embeddings
            await self.vector_service.insert_document_embeddings(
                doc_id=doc_id,
                chunks=chunks,
                metadata={
                    'filename': doc.filename,
                    'file_type': doc.file_type,
                    'path': doc.path
                }
            )
            
            print(f"  Embedded: {doc.filename} ({len(chunks)} chunks)")
    
    async def discover_and_ingest_documents(self):
        """Scan directory and ingest all supported documents"""
        
        supported_extensions = {
            '.pdf': self.process_pdf,
            '.docx': self.process_docx,
            '.xlsx': self.process_excel,
            '.csv': self.process_csv,
            '.txt': self.process_text,
            '.md': self.process_text
        }
        
        # Scan directory recursively
        file_paths = []
        for ext in supported_extensions.keys():
            file_paths.extend(self.source_directory.rglob(f"*{ext}"))
        
        print(f"Found {len(file_paths)} documents to process")
        
        # Process documents in parallel
        tasks = []
        for i, file_path in enumerate(file_paths):
            doc_id = f"DOC-{i+1:04d}"
            ext = file_path.suffix.lower()
            
            if ext in supported_extensions:
                task = self.process_document(
                    doc_id, 
                    file_path, 
                    supported_extensions[ext]
                )
                tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        # Store documents
        for doc in results:
            if doc:
                self.documents[doc.id] = doc
    
    async def process_document(self, doc_id: str, file_path: Path, processor_func):
        """Process a single document"""
        
        try:
            # Placeholder: Old schema extraction removed
            # Will be replaced by dynamic schema discovery
            
            content, metadata = await processor_func(file_path)
            
            # Filename metadata extraction will be done by schema discovery phase
            filename_metadata = {}
            
            doc = Document(
                id=doc_id,
                path=str(file_path),
                filename=file_path.name,
                file_type=file_path.suffix[1:],
                content=content,
                metadata=metadata,
                department=filename_metadata.get('department'),
                doc_type=filename_metadata.get('doc_type'),
                doc_subtype=filename_metadata.get('doc_subtype'),
                doc_number=filename_metadata.get('doc_number'),
                revision=filename_metadata.get('revision')
            )
            
            # Extract basic structure
            doc.sections = self.extract_sections(content)
            
            return doc
            
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            return None
    
    async def process_pdf(self, file_path: Path) -> Tuple[str, Dict]:
        """Extract content from PDF"""
        try:
            from pypdf import PdfReader
            
            reader = PdfReader(str(file_path))
            content_parts = []
            
            for page_num, page in enumerate(reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    content_parts.append(text)
            
            content = "\n\n".join(content_parts)
            
            if not content.strip():
                content = f"[PDF with no extractable text: {file_path.name}]"
            
            metadata = {
                "source": str(file_path),
                "type": "pdf",
                "pages": len(reader.pages),
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
        except Exception as e:
            logger.error(f"Error processing PDF {file_path}: {e}")
            content = f"[Error processing PDF: {file_path.name}]"
            metadata = {
                "source": str(file_path),
                "type": "pdf",
                "error": str(e),
                "processed_at": datetime.now().isoformat()
        }
        return content, metadata
    
    def _extract_tables_from_xml(self, file_path: Path) -> List[str]:
        """
        Fallback: Extract tables directly from DOCX XML when python-docx fails
        DOCX files are ZIP archives containing XML files
        """
        import zipfile
        import xml.etree.ElementTree as ET
        
        table_texts = []
        
        try:
            with zipfile.ZipFile(file_path, 'r') as docx_zip:
                # Read the main document XML
                try:
                    xml_content = docx_zip.read('word/document.xml')
                except KeyError:
                    logger.warning(f"No document.xml found in {file_path.name}")
                    return []
                
                # Parse XML
                root = ET.fromstring(xml_content)
                
                # Office Open XML namespace
                namespaces = {
                    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
                    'v': 'urn:schemas-microsoft-com:vml',
                    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
                }
                
                # Find all table elements
                tables = root.findall('.//w:tbl', namespaces)
                
                for table_idx, table in enumerate(tables):
                    try:
                        table_rows = []
                        
                        # Find all rows in the table
                        rows = table.findall('.//w:tr', namespaces)
                        
                        for row in rows:
                            row_cells = []
                            
                            # Find all cells in the row
                            cells = row.findall('.//w:tc', namespaces)
                            
                            for cell in cells:
                                # Extract text from all paragraphs in the cell
                                cell_texts = []
                                paragraphs = cell.findall('.//w:p', namespaces)
                                
                                for para in paragraphs:
                                    # Get all text elements
                                    text_elements = para.findall('.//w:t', namespaces)
                                    para_text = ''.join(t.text or '' for t in text_elements)
                                    if para_text.strip():
                                        cell_texts.append(para_text.strip())
                                
                                # Join multiple paragraphs in a cell with space
                                cell_text = ' '.join(cell_texts)
                                row_cells.append(cell_text)
                            
                            # Only add row if it has content
                            if any(cell.strip() for cell in row_cells):
                                row_text = " | ".join(row_cells)
                                table_rows.append(row_text)
                        
                        # Add table content if we extracted anything
                        if table_rows:
                            table_texts.extend(table_rows)
                            logger.debug(f"XML fallback extracted {len(table_rows)} rows from table {table_idx}")
                    
                    except Exception as table_error:
                        logger.debug(f"XML fallback failed for table {table_idx}: {table_error}")
                        continue
        
        except Exception as e:
            logger.debug(f"XML fallback failed for {file_path.name}: {e}")
        
        return table_texts
    
    async def process_docx(self, file_path: Path) -> Tuple[str, Dict]:
        """
        Extract content from Word document using hybrid approach:
        1. Try python-docx for paragraphs and tables
        2. Fall back to XML parsing for tables if needed
        """
        try:
            from docx import Document
            
            doc = Document(str(file_path))
            content_parts = []
            tables_extracted = 0
            tables_failed = 0
            tables_xml_fallback = 0
            
            # Extract paragraphs (python-docx works well for this)
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    content_parts.append(text)
            
            # Try to extract tables with python-docx first
            table_failures = []
            for table_idx, table in enumerate(doc.tables):
                try:
                    table_text = []
                    for row in table.rows:
                        try:
                            row_text = " | ".join(cell.text.strip() for cell in row.cells)
                            if row_text.strip():
                                table_text.append(row_text)
                        except Exception as row_error:
                            # Mark table as problematic
                            logger.debug(f"Row error in table {table_idx}: {row_error}")
                            raise  # Trigger fallback for this table
                    
                    if table_text:
                        content_parts.extend(table_text)
                        tables_extracted += 1
                
                except Exception as table_error:
                    # Track which tables failed
                    tables_failed += 1
                    table_failures.append(table_idx)
                    logger.debug(f"Table {table_idx} failed with python-docx: {table_error}")
            
            # If any tables failed, try XML fallback for ALL tables
            # (easier than trying to map specific table indices)
            if table_failures and len(doc.tables) > 0:
                logger.info(f"Attempting XML fallback for {file_path.name} ({len(table_failures)} tables failed)")
                xml_table_content = self._extract_tables_from_xml(file_path)
                
                if xml_table_content:
                    # If we got content from XML, use it for failed tables
                    # Note: This is a simple approach - we add ALL XML-extracted table content
                    # A more sophisticated approach would match specific tables
                    content_parts.extend(xml_table_content)
                    tables_xml_fallback = len(xml_table_content)
                    logger.info(f"XML fallback recovered {tables_xml_fallback} table rows")
            
            content = "\n\n".join(content_parts)
            
            if not content.strip():
                content = f"[DOCX with no extractable text: {file_path.name}]"
            
            metadata = {
                "source": str(file_path),
                "type": "docx",
                "paragraphs": len(doc.paragraphs),
                "tables_total": len(doc.tables),
                "tables_extracted": tables_extracted,
                "tables_failed": tables_failed,
                "tables_xml_fallback": tables_xml_fallback,
                "extraction_method": "hybrid" if tables_xml_fallback > 0 else "python-docx",
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
        
        except Exception as e:
            logger.error(f"Error processing DOCX {file_path}: {e}")
            content = f"[Error processing DOCX: {file_path.name}]"
            metadata = {
                "source": str(file_path),
                "type": "docx",
                "error": str(e),
            "processed_at": datetime.now().isoformat()
        }
        return content, metadata
    
    async def process_excel(self, file_path: Path) -> Tuple[str, Dict]:
        """Extract content from Excel"""
        try:
            import pandas as pd
            import warnings
            
            # Suppress openpyxl header/footer warnings
            warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')
            
            # Read all sheets
            excel_file = pd.ExcelFile(str(file_path))
            content_parts = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                
                # Add sheet header
                content_parts.append(f"=== Sheet: {sheet_name} ===")
                
                # Convert dataframe to text representation
                # Get column headers
                headers = " | ".join(str(col) for col in df.columns)
                content_parts.append(headers)
                
                # Get rows (limit to avoid huge outputs)
                for idx, row in df.head(100).iterrows():
                    row_text = " | ".join(str(val) for val in row.values)
                    content_parts.append(row_text)
                
                if len(df) > 100:
                    content_parts.append(f"... ({len(df) - 100} more rows)")
                
                content_parts.append("")  # Empty line between sheets
            
            content = "\n".join(content_parts)
            
            if not content.strip():
                content = f"[Excel with no extractable data: {file_path.name}]"
            
            metadata = {
                "source": str(file_path),
                "type": "xlsx",
                "sheets": len(excel_file.sheet_names),
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
        except Exception as e:
            logger.error(f"Error processing Excel {file_path}: {e}")
            content = f"[Error processing Excel: {file_path.name}]"
            metadata = {
                "source": str(file_path),
                "type": "xlsx",
                "error": str(e),
            "processed_at": datetime.now().isoformat()
        }
        return content, metadata
    
    async def process_csv(self, file_path: Path) -> Tuple[str, Dict]:
        """Extract content from CSV"""
        try:
            import pandas as pd
            
            df = pd.read_csv(str(file_path))
            content_parts = []
            
            # Get column headers
            headers = " | ".join(str(col) for col in df.columns)
            content_parts.append(headers)
            
            # Get rows (limit to avoid huge outputs)
            for idx, row in df.head(100).iterrows():
                row_text = " | ".join(str(val) for val in row.values)
                content_parts.append(row_text)
            
            if len(df) > 100:
                content_parts.append(f"... ({len(df) - 100} more rows)")
            
            content = "\n".join(content_parts)
            
            if not content.strip():
                content = f"[CSV with no extractable data: {file_path.name}]"
            
            metadata = {
                "source": str(file_path),
                "type": "csv",
                "rows": len(df),
                "columns": len(df.columns),
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
        except Exception as e:
            logger.error(f"Error processing CSV {file_path}: {e}")
            content = f"[Error processing CSV: {file_path.name}]"
            metadata = {
                "source": str(file_path),
                "type": "csv",
                "error": str(e),
            "processed_at": datetime.now().isoformat()
        }
        return content, metadata
    
    async def process_text(self, file_path: Path) -> Tuple[str, Dict]:
        """Extract content from text file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
        
            if not content.strip():
                content = f"[Empty text file: {file_path.name}]"
        
            metadata = {
                "source": str(file_path),
                "type": "txt",
                "size_bytes": file_path.stat().st_size,
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
        except Exception as e:
            logger.error(f"Error processing text file {file_path}: {e}")
            content = f"[Error processing text file: {file_path.name}]"
            metadata = {
                "source": str(file_path),
                "type": "text",
                "error": str(e),
                "processed_at": datetime.now().isoformat()
            }
            return content, metadata
    
    def extract_sections(self, content: str) -> List[Dict]:
        """Extract document sections (simplified)"""
        # Placeholder - implement proper section detection
        sections = []
        paragraphs = content.split('\n\n')
        
        for i, para in enumerate(paragraphs[:10]):  # Limit for demo
            if para.strip():
                sections.append({
                    'id': f'section-{i+1}',
                    'content': para.strip(),
                    'position': i
                })
        
        return sections
    
    async def analyze_corpus(self):
        """Perform corpus-wide analysis using LLM"""
        
        # Build corpus summary
        corpus_summary = self.build_corpus_summary()
        
        # LLM analysis prompt
        analysis_prompt = f"""
        Analyze this document collection and provide:
        
        1. Primary purpose and domain
        2. Key document types and their roles
        3. Common terminology and entity types
        4. Implicit organizational structure
        5. Likely relationships between documents
        
        Corpus Summary:
        {json.dumps(corpus_summary, indent=2)}
        
        Provide analysis as structured JSON.
        """
        
        # Call LLM (placeholder)
        self.corpus_understanding = await self.call_llm_analysis(analysis_prompt)
        
        return self.corpus_understanding
    
    def build_corpus_summary(self) -> Dict:
        """Create high-level corpus summary"""
        
        summary = {
            'total_documents': len(self.documents),
            'document_types': {},
            'sample_documents': []
        }
        
        # Count document types
        for doc in self.documents.values():
            doc_type = doc.file_type
            summary['document_types'][doc_type] = \
                summary['document_types'].get(doc_type, 0) + 1
        
        # Add sample documents
        for doc in list(self.documents.values())[:5]:
            summary['sample_documents'].append({
                'id': doc.id,
                'filename': doc.filename,
                'type': doc.file_type,
                'content_preview': doc.content[:200]
            })
        
        return summary
    
    async def extract_and_resolve_entities(self):
        """
        Multi-phase entity extraction (SOW-inspired batched approach):
        Phase 1: Fast extraction (filename + keywords + references)
        Phase 2: Batched LLM enrichment (intelligent taxonomy application)
        Phase 3: Entity resolution and indexing
        """
        
        # Phase 1: Fast extraction for all documents
        print("Baseline extraction (filename + keywords + references)...")
        for doc_id, doc in self.documents.items():
            entities = await self.extract_entities_from_document(doc)
            doc.entities = entities
            
        print(f"  ✓ Baseline entities extracted from {len(self.documents)} documents")
        
        # Phase 2: Batched LLM enrichment (like SOW pipeline - process in batches)
        print("LLM enrichment (batched for efficiency)...")
        await self.enrich_entities_with_llm_batch()
        
        # Phase 3: Build entity index and resolve variations
        print("Building entity index...")
        for doc_id, doc in self.documents.items():
            for entity in doc.entities:
                entity_key = self.normalize_entity(entity['text'])
                self.entity_index[entity_key].append(doc_id)
        
        print("Resolving entity variations...")
        await self.resolve_entity_variations()
    
    async def extract_entities_from_document(self, doc: Document) -> List[Dict]:
        """
        Multi-strategy entity extraction:
        1. Filename metadata (fast baseline)
        2. Keyword matching from taxonomy (fast enrichment)
        3. Document reference extraction (fast cross-linking)
        
        Note: LLM analysis is done in batches separately for efficiency
        """
        
        try:
            import re
            # Placeholder: Old schema removed - will use discovered schema
            DEPARTMENTS = {}
            DOCUMENT_TYPES = {}
            ORGANIZATION_LEVELS = []
            
            entities = []
            seen_entities = set()
            
            # Strategy 1: Filename metadata (instant, high confidence)
            if doc.department:
                entities.append({
                    'type': 'department',
                    'text': doc.department,
                    'confidence': 0.99,
                    'source': 'filename'
                })
                seen_entities.add(('department', doc.department.lower()))
            
            if doc.doc_type:
                entities.append({
                    'type': 'document_type',
                    'text': doc.doc_type,
                    'confidence': 0.99,
                    'source': 'filename'
                })
                seen_entities.add(('document_type', doc.doc_type.lower()))
            
            # Strategy 2: Keyword matching against taxonomy (fast, medium confidence)
            content_sample = doc.content[:5000].lower()
            
            # Check for department keywords in content
            for dept_name, keywords in DEPARTMENTS.items():
                if any(keyword in content_sample for keyword in keywords):
                    entity_key = ('department', dept_name.lower())
                    if entity_key not in seen_entities:
                        seen_entities.add(entity_key)
                        entities.append({
                            'type': 'department',
                            'text': dept_name,
                            'confidence': 0.80,
                            'source': 'keyword_match'
                        })
            
            # Check for organization level keywords
            for org_level, keywords in ORGANIZATION_LEVELS.items():
                if any(keyword in content_sample for keyword in keywords):
                    entity_key = ('organization', org_level.lower())
                    if entity_key not in seen_entities:
                        seen_entities.add(entity_key)
                        entities.append({
                            'type': 'organization',
                            'text': org_level,
                            'confidence': 0.75,
                            'source': 'keyword_match'
                        })
            
            # Strategy 3: Extract document cross-references (high value)
            id_pattern = r'\b[A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?\b'
            doc_ids_found = re.findall(id_pattern, doc.content[:5000])
            
            for doc_ref in set(doc_ids_found):
                # Skip if it's the document's own ID
                if doc_ref.upper() in doc.filename.upper():
                    continue
                    
                entity_key = ('document_reference', doc_ref.lower())
                if entity_key not in seen_entities:
                    seen_entities.add(entity_key)
                    entities.append({
                        'type': 'document_reference',
                        'text': doc_ref,
                        'confidence': 0.95,
                        'source': 'content'
                    })
            
            return entities
            
        except Exception as e:
            logger.error(f"Entity extraction failed for {doc.filename}: {e}")
            entities = []
            if doc.department:
                entities.append({'type': 'department', 'text': doc.department, 'confidence': 0.99, 'source': 'filename'})
            if doc.doc_type:
                entities.append({'type': 'document_type', 'text': doc.doc_type, 'confidence': 0.99, 'source': 'filename'})
            return entities
    
    async def enrich_entities_with_llm_batch(self, batch_size: int = 10):
        """
        Enrich entities using batched LLM calls (SOW-inspired approach)
        Process multiple documents in each LLM call for efficiency
        """
        
        # Placeholder: Old schema removed - will use discovered schema
        DEPARTMENTS = {}
        DOCUMENT_TYPES = {}
        ORGANIZATION_LEVELS = {}
        
        doc_list = list(self.documents.values())
        total_docs = len(doc_list)
        enriched_count = 0
        
        # Process in batches
        for i in range(0, total_docs, batch_size):
            batch = doc_list[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (total_docs + batch_size - 1) // batch_size
            
            import time
            start_time = time.time()
            print(f"  Processing batch {batch_num}/{total_batches} ({len(batch)} documents)... ", end='', flush=True)
            
            try:
                # Build batch prompt with multiple documents
                batch_docs_info = []
                for doc in batch:
                    batch_docs_info.append({
                        'filename': doc.filename,
                        'doc_id': doc.id,
                        'content_preview': doc.content[:2000]  # 2K per doc
                    })
                
                # Call LLM with batch
                batch_results = await self._analyze_document_batch_with_llm(batch_docs_info)
                
                # Apply results to documents
                for doc, llm_entities in zip(batch, batch_results):
                    if llm_entities:
                        # Add LLM entities to existing entities
                        existing_keys = {(e['type'], e['text'].lower()) for e in doc.entities}
                        
                        for entity in llm_entities:
                            entity_key = (entity['type'], entity['text'].lower())
                            if entity_key not in existing_keys:
                                entity['source'] = 'llm_batch'
                                doc.entities.append(entity)
                                existing_keys.add(entity_key)
                        
                        enriched_count += 1
                
                elapsed = time.time() - start_time
                print(f"✓ ({elapsed:.1f}s)")
                
            except Exception as e:
                elapsed = time.time() - start_time
                print(f"✗ FAILED ({elapsed:.1f}s)")
                logger.warning(f"Batch {batch_num} LLM enrichment failed: {e}")
                continue
        
        print(f"  ✓ LLM enriched {enriched_count}/{total_docs} documents")
    
    async def _analyze_document_batch_with_llm(self, batch_docs_info: List[Dict]) -> List[List[Dict]]:
        """
        Analyze a batch of documents with single LLM call
        Returns list of entity lists (one per document in batch)
        """
        
        # Placeholder: Old schema removed - will use discovered schema
        DEPARTMENTS = {}
        DOCUMENT_TYPES = {}
        ORGANIZATION_LEVELS = {}
        import json
        
        # Build taxonomy strings
        dept_list = ', '.join(DEPARTMENTS.keys())
        type_list = ', '.join(DOCUMENT_TYPES.keys())
        org_list = ', '.join(ORGANIZATION_LEVELS.keys())
        
        # Build batch prompt
        docs_section = ""
        for i, doc_info in enumerate(batch_docs_info, 1):
            docs_section += f"""
Document {i}:
- Filename: {doc_info['filename']}
- ID: {doc_info['doc_id']}
- Content Preview: {doc_info['content_preview'][:1500]}

---
"""
        
        prompt = f"""You are analyzing a batch of technical documents. For each document, identify relevant entities from the provided taxonomy.

TAXONOMY:
- Departments: {dept_list}
- Document Types: {type_list}
- Organization Levels: {org_list}

DOCUMENTS TO ANALYZE:
{docs_section}

TASK:
For each document, extract:
1. Primary and secondary departments mentioned or relevant
2. Additional document types that apply
3. Organization levels mentioned (Sector, Division, Campus, Program)
4. Key standards, specifications, or technical terms

Return a JSON object with this structure:
{{
  "doc_1": [
    {{"type": "department", "text": "Engineering", "confidence": 0.9}},
    {{"type": "standard", "text": "ISO-9001", "confidence": 0.85}}
  ],
  "doc_2": [...],
  ...
}}

Be selective - only extract clearly relevant entities. Use exact names from the taxonomy lists."""

        try:
            # Call LLM
            if self.llm_provider == "claude":
                response = await self._call_claude(prompt)
            else:
                response = await self._call_openai(prompt)
            
            # Parse response
            import re
            json_match = re.search(r'\{[^{]*"doc_\d+"[^}]*\}', response, re.DOTALL)
            if not json_match:
                # Try to extract any JSON object
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
            
            if json_match:
                results_dict = json.loads(json_match.group())
                
                # Convert to list format matching batch order
                batch_results = []
                for i in range(len(batch_docs_info)):
                    doc_key = f"doc_{i+1}"
                    entities = results_dict.get(doc_key, [])
                    batch_results.append(entities)
                
                return batch_results
            else:
                logger.debug("No JSON found in batch LLM response")
                return [[] for _ in batch_docs_info]
                
        except Exception as e:
            logger.debug(f"Batch LLM enrichment failed: {e}")
            return [[] for _ in batch_docs_info]
    
    async def _extract_entities_with_llm(self, doc: Document, content_sample: str) -> List[Dict]:
        """Use LLM to extract and classify entities from document"""
        
        try:
            # Placeholder: Old schema removed - will use discovered schema
            DEPARTMENTS = {}
            DOCUMENT_TYPES = {}
            ORGANIZATION_LEVELS = {}
            import os
            
            # Build taxonomy for LLM
            dept_list = list(DEPARTMENTS.keys())
            type_list = list(DOCUMENT_TYPES.keys())
            org_list = list(ORGANIZATION_LEVELS.keys())
            
            prompt = f"""Analyze this document and extract relevant entities from the provided taxonomy.

Document: {doc.filename}
Content Preview: {content_sample[:3000]}

TAXONOMY:
Departments: {', '.join(dept_list)}
Document Types: {', '.join(type_list)}
Organization Levels: {', '.join(org_list)}

Task:
1. Identify which DEPARTMENTS are mentioned or relevant (choose from list above)
2. Identify which additional DOCUMENT TYPES apply (beyond filename classification)
3. Identify any ORGANIZATION LEVELS mentioned
4. Extract any standards, requirements, or technical specifications mentioned

Return ONLY a JSON array with this exact format:
[
  {{"type": "department", "text": "ExactNameFromList", "confidence": 0.9}},
  {{"type": "standard", "text": "ISO-9001", "confidence": 0.85}}
]

Be selective - only extract entities that are clearly mentioned or highly relevant."""

            # Call LLM
            if self.llm_provider == "claude":
                response = await self._call_claude(prompt)
            else:
                response = await self._call_openai(prompt)
            
            # Parse JSON response
            import json
            import re
            # Extract JSON from response (LLM might include explanation)
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                entities = json.loads(json_match.group())
                # Add source to each entity
                for entity in entities:
                    entity['source'] = 'llm'
                return entities
            else:
                logger.debug(f"No JSON found in LLM response for {doc.filename}")
                return []
                
        except Exception as e:
            logger.debug(f"LLM entity extraction failed for {doc.filename}: {e}")
            return []
    
    async def _call_claude(self, prompt: str, max_tokens: int = 2048) -> str:
        """Call Anthropic Claude API with timeout"""
        try:
            import anthropic
            import os
            
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                logger.warning("ANTHROPIC_API_KEY not found in environment")
                return ""
            
            # Use async client
            client = anthropic.AsyncAnthropic(api_key=api_key)
            
            # Add timeout wrapper
            async def make_call():
                message = await client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=max_tokens,
                    temperature=0.1,
                    messages=[{"role": "user", "content": prompt}]
                )
                return message.content[0].text
            
            # 30 second timeout per call
            return await asyncio.wait_for(make_call(), timeout=30.0)
            
        except asyncio.TimeoutError:
            logger.warning("Claude API call timed out after 30s")
            return ""
        except Exception as e:
            logger.warning(f"Claude API call failed: {e}")
            return ""
    
    async def _call_openai(self, prompt: str, max_tokens: int = 2048) -> str:
        """Call OpenAI GPT API with timeout"""
        try:
            import openai
            import os
            
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                logger.warning("OPENAI_API_KEY not found in environment")
                return ""
            
            # Use async client
            client = openai.AsyncOpenAI(api_key=api_key)
            
            # Add timeout wrapper
            async def make_call():
                response = await client.chat.completions.create(
                    model="gpt-4-turbo-preview",
                    temperature=0.1,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
            
            # 30 second timeout per call
            return await asyncio.wait_for(make_call(), timeout=30.0)
            
        except asyncio.TimeoutError:
            logger.warning("OpenAI API call timed out after 30s")
            return ""
        except Exception as e:
            logger.warning(f"OpenAI API call failed: {e}")
            return ""
    
    def normalize_entity(self, entity_text: str) -> str:
        """Normalize entity text for matching"""
        return entity_text.lower().strip()
    
    async def resolve_entity_variations(self):
        """Resolve different names for the same entity using LLM"""
        # Placeholder - implement entity resolution logic
        pass
    
    async def discover_relationships(self):
        """Discover relationships between documents"""
        
        # 1. Direct citations
        await self.find_direct_citations()
        
        # 2. Entity co-occurrence
        await self.find_entity_cooccurrence_relationships()
        
        # 3. Content similarity
        await self.find_content_similarity_relationships()
        
        # 4. LLM-inferred relationships
        await self.find_llm_inferred_relationships()
    
    async def find_direct_citations(self):
        """Find explicit document references"""
        
        for doc_id, doc in self.documents.items():
            # Look for patterns like "See Document X", "Reference: Y", etc.
            # Simplified pattern matching
            content_lower = doc.content.lower()
            
            for other_id, other_doc in self.documents.items():
                if other_id != doc_id:
                    # Check if other document is mentioned
                    if other_doc.filename.lower() in content_lower:
                        rel = DocumentRelationship(
                            source_id=doc_id,
                            target_id=other_id,
                            relationship_type="REFERENCES",
                            confidence=0.9,
                            evidence=[f"Direct citation in {doc.filename}"]
                        )
                        self.relationships.append(rel)
                        self.cross_references[doc_id].add(other_id)
    
    async def find_entity_cooccurrence_relationships(self):
        """Find relationships based on shared entities"""
        
        # Build co-occurrence matrix
        doc_ids = list(self.documents.keys())
        n = len(doc_ids)
        
        for i in range(n):
            for j in range(i+1, n):
                doc1_id = doc_ids[i]
                doc2_id = doc_ids[j]
                
                # Find shared entities
                entities1 = set(e['text'] for e in self.documents[doc1_id].entities)
                entities2 = set(e['text'] for e in self.documents[doc2_id].entities)
                
                shared = entities1 & entities2
                
                if len(shared) >= 3:  # Threshold for significance
                    rel = DocumentRelationship(
                        source_id=doc1_id,
                        target_id=doc2_id,
                        relationship_type="RELATED_TO",
                        confidence=min(0.95, len(shared) * 0.15),
                        evidence=[f"Shares {len(shared)} entities: {list(shared)[:5]}"],
                        metadata={'shared_entities': list(shared)}
                    )
                    self.relationships.append(rel)
    
    async def find_content_similarity_relationships(self):
        """Find relationships based on semantic similarity using pgvector"""
        
        # For each document, find similar documents using vector search
        for doc_id in list(self.documents.keys())[:20]:  # Limit for demo
            similar_docs = await self.vector_service.find_similar_documents(
                doc_id=doc_id,
                top_k=5
            )
            
            for similar in similar_docs:
                if similar['similarity'] > 0.7:  # Threshold
                    rel = DocumentRelationship(
                        source_id=doc_id,
                        target_id=similar['doc_id'],
                        relationship_type="SEMANTICALLY_SIMILAR",
                        confidence=similar['similarity'],
                        evidence=[f"Vector similarity: {similar['similarity']:.3f}"],
                        metadata={'similarity_score': similar['similarity']}
                    )
                    self.relationships.append(rel)
    
    async def find_llm_inferred_relationships(self):
        """Use LLM to infer implicit relationships"""
        
        # For document pairs with some connection, ask LLM to analyze
        for rel in self.relationships[:10]:  # Limit for demo
            doc1 = self.documents[rel.source_id]
            doc2 = self.documents[rel.target_id]
            
            prompt = f"""
            Analyze the relationship between these two documents:
            
            Document 1: {doc1.filename}
            Content: {doc1.content[:500]}
            
            Document 2: {doc2.filename}
            Content: {doc2.content[:500]}
            
            What is the nature of their relationship?
            Options: GOVERNS, IMPLEMENTS, SUPPORTS, SUPERSEDES, CONFLICTS_WITH
            
            Return JSON with relationship_type and explanation.
            """
            
            # Placeholder LLM call
            # result = await self.call_llm_analysis(prompt)
    
    def build_interaction_matrix(self):
        """Build document interaction matrix"""
        
        n = len(self.documents)
        self.interaction_matrix = np.zeros((n, n))
        
        doc_ids = list(self.documents.keys())
        id_to_idx = {doc_id: i for i, doc_id in enumerate(doc_ids)}
        
        # Populate matrix based on relationships
        for rel in self.relationships:
            i = id_to_idx[rel.source_id]
            j = id_to_idx[rel.target_id]
            self.interaction_matrix[i, j] = rel.confidence
            self.interaction_matrix[j, i] = rel.confidence  # Symmetric
        
        print(f"Interaction matrix shape: {self.interaction_matrix.shape}")
        print(f"Non-zero connections: {np.count_nonzero(self.interaction_matrix)}")
    
    async def detect_clusters_and_hierarchies(self):
        """Detect document clusters using vector similarity and scikit-learn"""
        
        try:
            from sklearn.cluster import AgglomerativeClustering
            from sklearn.metrics.pairwise import cosine_similarity
        
            # Get all document embeddings from pgvector
            doc_ids = list(self.documents.keys())
            embeddings_map = {}
            
            print("Retrieving document embeddings for clustering...")
            
            # Get first chunk embedding for each document (as document representative)
            for doc_id in doc_ids:
                try:
                    # Query for first chunk of each document
                    async with self.vector_service.pool.acquire() as conn:
                        result = await conn.fetchrow("""
                            SELECT embedding 
                            FROM document_embeddings 
                            WHERE doc_id = $1 
                            ORDER BY chunk_id 
                            LIMIT 1
                        """, doc_id)
                        
                        if result and result['embedding']:
                            embeddings_map[doc_id] = np.array(result['embedding'])
                
                except Exception as e:
                    logger.debug(f"Could not get embedding for {doc_id}: {e}")
                    continue
            
            if len(embeddings_map) < 2:
                logger.warning("Not enough embeddings for clustering, using fallback")
                # Fallback: each document is its own cluster
                clusters = {f"cluster-{i}": [doc_id] for i, doc_id in enumerate(doc_ids)}
                self.document_clusters = clusters
                await self.detect_document_hierarchies()
                return
            
            # Create embedding matrix
            valid_doc_ids = list(embeddings_map.keys())
            embedding_matrix = np.array([embeddings_map[doc_id] for doc_id in valid_doc_ids])
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(embedding_matrix)
            
            # Convert similarity to distance for clustering
            distance_matrix = 1 - similarity_matrix
            
            # Print similarity statistics for debugging
            print(f"Similarity matrix - Mean: {similarity_matrix.mean():.3f}, Max: {similarity_matrix.max():.3f}, Min: {similarity_matrix.min():.3f}")
            
            # Adjust distance matrix based on metadata similarity
            # Documents with same department/type should be closer
            metadata_boosts = 0
            for i, doc_id_i in enumerate(valid_doc_ids):
                for j, doc_id_j in enumerate(valid_doc_ids):
                    if i != j:
                        doc_i = self.documents[doc_id_i]
                        doc_j = self.documents[doc_id_j]
                        
                        # Boost similarity for same department
                        if doc_i.department and doc_i.department == doc_j.department:
                            distance_matrix[i, j] *= 0.6  # Reduce distance by 40%
                            metadata_boosts += 1
                        
                        # Boost similarity for same doc type
                        if doc_i.doc_type and doc_i.doc_type == doc_j.doc_type:
                            distance_matrix[i, j] *= 0.8  # Reduce distance by 20%
                            metadata_boosts += 1
            
            print(f"Applied {metadata_boosts} metadata-based similarity boosts")
            
            # Perform hierarchical clustering with more aggressive threshold
            # Lower threshold = more clusters, higher threshold = fewer clusters
            clustering = AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=0.55,  # Higher threshold for more grouping
                metric='precomputed',
                linkage='average'
            )
            
            cluster_labels = clustering.fit_predict(distance_matrix)
            
            # Print cluster distribution
            unique_labels, counts = np.unique(cluster_labels, return_counts=True)
            print(f"Cluster distribution:")
            print(f"  Total clusters: {len(unique_labels)}")
            print(f"  Largest cluster: {counts.max()} documents")
            print(f"  Average cluster size: {counts.mean():.1f} documents")
            print(f"  Singleton clusters: {np.sum(counts == 1)}")
            
            # Group documents by cluster
            clusters = {}
            for doc_id, label in zip(valid_doc_ids, cluster_labels):
                cluster_key = f"cluster-{label}"
                if cluster_key not in clusters:
                    clusters[cluster_key] = []
                clusters[cluster_key].append(doc_id)
            
            # Add any documents without embeddings as individual clusters
            embedded_docs = set(valid_doc_ids)
            cluster_id = max(int(k.split('-')[1]) for k in clusters.keys()) + 1 if clusters else 0
            for doc_id in doc_ids:
                if doc_id not in embedded_docs:
                    clusters[f"cluster-{cluster_id}"] = [doc_id]
                    cluster_id += 1
            
            # Post-process: Force-merge small clusters with same department+type
            clusters = self._merge_clusters_by_metadata(clusters)
            
            self.document_clusters = clusters
            
            print(f"Final: {len(clusters)} clusters from {len(doc_ids)} documents")
            cluster_sizes = [len(docs) for docs in clusters.values()]
            if cluster_sizes:
                print(f"  Largest: {max(cluster_sizes)}, Average: {np.mean(cluster_sizes):.1f}, Singletons: {sum(1 for s in cluster_sizes if s == 1)}")
            
            # Detect hierarchies using citation analysis
            await self.detect_document_hierarchies()
            
        except Exception as e:
            logger.error(f"Clustering failed: {e}")
            # Fallback: use relationship-based clustering
            await self._fallback_relationship_clustering()
    
    def _merge_clusters_by_metadata(self, clusters: dict) -> dict:
        """Merge clusters that have the same department and document type"""
        
        # Group clusters by (department, doc_type)
        metadata_groups = defaultdict(list)
        
        for cluster_id, doc_ids in clusters.items():
            # Get representative metadata (from first doc in cluster)
            if doc_ids:
                first_doc = self.documents[doc_ids[0]]
                metadata_key = (first_doc.department, first_doc.doc_type)
                metadata_groups[metadata_key].append(cluster_id)
        
        # Merge clusters with same metadata
        merged_clusters = {}
        new_cluster_id = 0
        
        for metadata_key, cluster_ids in metadata_groups.items():
            if len(cluster_ids) == 1:
                # Single cluster for this metadata - keep as is
                merged_clusters[f"cluster-{new_cluster_id}"] = clusters[cluster_ids[0]]
            else:
                # Multiple clusters with same metadata - merge them
                merged_docs = []
                for cluster_id in cluster_ids:
                    merged_docs.extend(clusters[cluster_id])
                merged_clusters[f"cluster-{new_cluster_id}"] = merged_docs
                print(f"  Merged {len(cluster_ids)} clusters with metadata {metadata_key} → {len(merged_docs)} docs")
            
            new_cluster_id += 1
        
        return merged_clusters
    
    async def _fallback_relationship_clustering(self):
        """Fallback clustering based on relationship matrix"""
        clusters = {}
        doc_ids = list(self.documents.keys())
        visited = set()
        cluster_id = 0
        
        for i, doc_id in enumerate(doc_ids):
            if doc_id not in visited:
                cluster = [doc_id]
                visited.add(doc_id)
                
                # Find connected documents (lower threshold for fallback)
                for j, other_id in enumerate(doc_ids):
                    if other_id not in visited and self.interaction_matrix[i, j] > 0.3:
                        cluster.append(other_id)
                        visited.add(other_id)
                
                clusters[f"cluster-{cluster_id}"] = cluster
                cluster_id += 1
        
        self.document_clusters = clusters
        print(f"Fallback clustering: Formed {len(clusters)} clusters")
        
        await self.detect_document_hierarchies()
    
    async def detect_document_hierarchies(self):
        """Detect hierarchical relationships (parent-child, governing-subordinate)"""
        
        # Analyze citation patterns
        in_degree = defaultdict(int)  # Number of times cited
        out_degree = defaultdict(int)  # Number of citations made
        
        for rel in self.relationships:
            if rel.relationship_type == "REFERENCES":
                out_degree[rel.source_id] += 1
                in_degree[rel.target_id] += 1
        
        # Documents with high in-degree may be governing documents
        governing_docs = []
        for doc_id, count in in_degree.items():
            if count >= 3:  # Threshold
                governing_docs.append((doc_id, count))
        
        governing_docs.sort(key=lambda x: x[1], reverse=True)
        
        print(f"Potential governing documents: {len(governing_docs)}")
        for doc_id, count in governing_docs[:5]:
            print(f"  - {self.documents[doc_id].filename} (cited {count} times)")
    
    async def build_knowledge_graph(self):
        """Construct Neo4j knowledge graph"""
        
        # Generate Cypher statements
        cypher_statements = []
        
        # 1. Create constraints
        cypher_statements.append("""
            CREATE CONSTRAINT document_id IF NOT EXISTS
            FOR (d:Document) REQUIRE d.id IS UNIQUE
        """)
        
        cypher_statements.append("""
            CREATE CONSTRAINT entity_id IF NOT EXISTS
            FOR (e:Entity) REQUIRE e.id IS UNIQUE
        """)
        
        # 2. Create document nodes
        for doc_id, doc in self.documents.items():
            # Properly escape strings for Cypher using JSON
            import json
            content_preview = json.dumps(doc.content[:200])[1:-1]  # Remove outer quotes
            filename = json.dumps(doc.filename)[1:-1]
            path = json.dumps(doc.path)[1:-1]
            file_type = json.dumps(doc.file_type)[1:-1]
            
            cypher = f"""
            CREATE (d:Document {{
                id: '{doc_id}',
                filename: '{filename}',
                path: '{path}',
                type: '{file_type}',
                content_preview: '{content_preview}',
                section_count: {len(doc.sections)},
                entity_count: {len(doc.entities)}
            }})
            """
            cypher_statements.append(cypher)
        
        # 3. Create entity nodes
        entity_id = 0
        entity_map = {}
        
        for entity_key, doc_ids in self.entity_index.items():
            entity_id += 1
            eid = f"ENT-{entity_id:05d}"
            entity_map[entity_key] = eid
            
            # Properly escape strings for Cypher using JSON
            entity_text = json.dumps(entity_key)[1:-1]  # Remove outer quotes
            
            cypher = f"""
            CREATE (e:Entity {{
                id: '{eid}',
                text: '{entity_text}',
                document_count: {len(doc_ids)},
                documents: {json.dumps(list(doc_ids))}
            }})
            """
            cypher_statements.append(cypher)
        
        # 4. Create document relationships
        for rel in self.relationships:
            cypher = f"""
            MATCH (d1:Document {{id: '{rel.source_id}'}}),
                  (d2:Document {{id: '{rel.target_id}'}})
            CREATE (d1)-[r:{rel.relationship_type} {{
                confidence: {rel.confidence},
                evidence: {json.dumps(rel.evidence[:1])}
            }}]->(d2)
            """
            cypher_statements.append(cypher)
        
        # 5. Create entity-document relationships
        for doc_id, doc in self.documents.items():
            for entity in doc.entities[:10]:  # Limit for demo
                entity_key = self.normalize_entity(entity['text'])
                if entity_key in entity_map:
                    eid = entity_map[entity_key]
                    cypher = f"""
                    MATCH (d:Document {{id: '{doc_id}'}}),
                          (e:Entity {{id: '{eid}'}})
                    CREATE (d)-[:MENTIONS {{
                        confidence: {entity.get('confidence', 0.8)}
                    }}]->(e)
                    """
                    cypher_statements.append(cypher)
        
        # 6. Create cluster nodes
        for cluster_id, doc_ids in self.document_clusters.items():
            cypher = f"""
            CREATE (c:Cluster {{
                id: '{cluster_id}',
                size: {len(doc_ids)},
                documents: {json.dumps(doc_ids)}
            }})
            """
            cypher_statements.append(cypher)
            
            # Link documents to cluster
            for doc_id in doc_ids:
                cypher = f"""
                MATCH (d:Document {{id: '{doc_id}'}}),
                      (c:Cluster {{id: '{cluster_id}'}})
                CREATE (d)-[:BELONGS_TO]->(c)
                """
                cypher_statements.append(cypher)
        
        # Save to file with UTF-8 encoding to handle Unicode characters
        output_file = self.source_directory / "knowledge_graph.cypher"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(cypher_statements))
        
        print(f"Generated {len(cypher_statements)} Cypher statements")
        print(f"Saved to: {output_file}")
        
        return cypher_statements
    
    async def generate_reports(self):
        """Generate comprehensive analysis reports"""
        
        reports = {
            'summary': self.generate_summary(),
            'document_inventory': self.generate_document_inventory(),
            'relationship_report': self.generate_relationship_report(),
            'entity_report': self.generate_entity_report(),
            'cluster_report': self.generate_cluster_report()
        }
        
        # Save reports
        output_dir = self.source_directory / "analysis_reports"
        output_dir.mkdir(exist_ok=True)
        
        for report_name, report_data in reports.items():
            output_file = output_dir / f"{report_name}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            print(f"Generated: {report_name}.json")
        
        # Generate markdown summary
        self.generate_markdown_report(reports, output_dir)
        
        return reports
    
    def generate_summary(self) -> Dict:
        """Generate overall analysis summary"""
        
        return {
            'analysis_timestamp': datetime.now().isoformat(),
            'source_directory': str(self.source_directory),
            'statistics': {
                'total_documents': len(self.documents),
                'total_relationships': len(self.relationships),
                'total_entities': len(self.entity_index),
                'total_clusters': len(self.document_clusters),
                'document_types': self.count_document_types()
            },
            'relationship_types': self.count_relationship_types(),
            'top_entities': self.get_top_entities(10),
            'corpus_understanding': self.corpus_understanding
        }
    
    def generate_document_inventory(self) -> Dict:
        """Generate detailed document inventory"""
        
        inventory = []
        for doc_id, doc in self.documents.items():
            inventory.append({
                'id': doc_id,
                'filename': doc.filename,
                'path': doc.path,
                'file_type': doc.file_type,
                'department': doc.department,
                'doc_type': doc.doc_type,
                'doc_subtype': doc.doc_subtype,
                'doc_number': doc.doc_number,
                'revision': doc.revision,
                'sections': len(doc.sections),
                'entities': len(doc.entities),
                'outgoing_references': len([r for r in self.relationships if r.source_id == doc_id]),
                'incoming_references': len([r for r in self.relationships if r.target_id == doc_id])
            })
        
        # Also generate summary by department and type
        dept_summary = defaultdict(int)
        type_summary = defaultdict(int)
        
        for doc in self.documents.values():
            if doc.department:
                dept_summary[doc.department] += 1
            if doc.doc_type:
                type_summary[doc.doc_type] += 1
        
        return {
            'documents': inventory,
            'total': len(inventory),
            'by_department': dict(dept_summary),
            'by_doc_type': dict(type_summary)
        }
    
    def generate_relationship_report(self) -> Dict:
        """Generate relationship analysis report"""
        
        relationships_by_type = defaultdict(list)
        
        for rel in self.relationships:
            relationships_by_type[rel.relationship_type].append({
                'source': self.documents[rel.source_id].filename,
                'target': self.documents[rel.target_id].filename,
                'confidence': rel.confidence,
                'evidence': rel.evidence
            })
        
        return {
            'total_relationships': len(self.relationships),
            'by_type': {k: len(v) for k, v in relationships_by_type.items()},
            'relationships': dict(relationships_by_type)
        }
    
    def generate_entity_report(self) -> Dict:
        """Generate entity analysis report"""
        
        entity_report = []
        
        for entity_key, doc_ids in self.entity_index.items():
            entity_report.append({
                'entity': entity_key,
                'document_count': len(doc_ids),
                'documents': [self.documents[doc_id].filename for doc_id in doc_ids]
            })
        
        # Sort by document count
        entity_report.sort(key=lambda x: x['document_count'], reverse=True)
        
        return {
            'total_entities': len(entity_report),
            'entities': entity_report
        }
    
    def generate_cluster_report(self) -> Dict:
        """Generate cluster analysis report"""
        
        cluster_report = []
        
        for cluster_id, doc_ids in self.document_clusters.items():
            cluster_report.append({
                'cluster_id': cluster_id,
                'size': len(doc_ids),
                'documents': [self.documents[doc_id].filename for doc_id in doc_ids]
            })
        
        return {
            'total_clusters': len(cluster_report),
            'clusters': cluster_report
        }
    
    def generate_markdown_report(self, reports: Dict, output_dir: Path):
        """Generate human-readable markdown report"""
        
        md_content = f"""# Document Analysis Report

## Analysis Summary

- **Analysis Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Source Directory:** `{self.source_directory}`
- **Total Documents:** {reports['summary']['statistics']['total_documents']}
- **Total Relationships:** {reports['summary']['statistics']['total_relationships']}
- **Total Entities:** {reports['summary']['statistics']['total_entities']}
- **Total Clusters:** {reports['summary']['statistics']['total_clusters']}

## Document Types

{self._format_dict_as_markdown_table(reports['summary']['statistics']['document_types'])}

## Relationship Types

{self._format_dict_as_markdown_table(reports['summary']['relationship_types'])}

## Top Entities (Cross-Document)

{self._format_top_entities_table(reports['summary']['top_entities'])}

## Document Clusters

"""
        
        for cluster in reports['cluster_report']['clusters']:
            md_content += f"\n### {cluster['cluster_id']} ({cluster['size']} documents)\n\n"
            for doc in cluster['documents']:
                md_content += f"- {doc}\n"
        
        md_content += "\n## Key Findings\n\n"
        md_content += "1. **Document Organization:** Analysis reveals document clusters and hierarchies\n"
        md_content += "2. **Cross-References:** Multiple documents reference each other, indicating interconnected information\n"
        md_content += "3. **Entity Distribution:** Key entities appear across multiple documents\n"
        md_content += "4. **Relationship Network:** Complex relationship network established between documents\n\n"
        
        md_content += "## Next Steps\n\n"
        md_content += "1. Review the generated Neo4j Cypher file: `knowledge_graph.cypher`\n"
        md_content += "2. Execute Cypher statements in Neo4j to build the knowledge graph\n"
        md_content += "3. Use Neo4j Browser to visualize and query the document relationships\n"
        md_content += "4. Implement conflict detection queries\n"
        md_content += "5. Set up hybrid search interface\n"
        
        output_file = output_dir / "ANALYSIS_REPORT.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        print(f"Generated: ANALYSIS_REPORT.md")
    
    def _format_dict_as_markdown_table(self, data: Dict) -> str:
        """Helper to format dictionary as markdown table"""
        if not data:
            return "No data available"
        
        lines = ["| Type | Count |", "|------|-------|"]
        for key, value in data.items():
            lines.append(f"| {key} | {value} |")
        return '\n'.join(lines)
    
    def _format_top_entities_table(self, entities: List) -> str:
        """Helper to format top entities as markdown table"""
        if not entities:
            return "No entities extracted"
        
        lines = ["| Entity | Document Count |", "|--------|----------------|"]
        for entity, count in entities:
            lines.append(f"| {entity} | {count} |")
        return '\n'.join(lines)
    
    def count_document_types(self) -> Dict[str, int]:
        """Count documents by type"""
        type_counts = defaultdict(int)
        for doc in self.documents.values():
            type_counts[doc.file_type] += 1
        return dict(type_counts)
    
    def count_relationship_types(self) -> Dict[str, int]:
        """Count relationships by type"""
        type_counts = defaultdict(int)
        for rel in self.relationships:
            type_counts[rel.relationship_type] += 1
        return dict(type_counts)
    
    def get_top_entities(self, n: int = 10) -> List[Tuple[str, int]]:
        """Get top N entities by document count"""
        entity_counts = [(entity, len(docs)) for entity, docs in self.entity_index.items()]
        entity_counts.sort(key=lambda x: x[1], reverse=True)
        return entity_counts[:n]
    
    async def call_llm_analysis(self, prompt: str) -> Dict:
        """Call LLM for analysis (placeholder)"""
        # In production, implement actual LLM API calls
        # Using Anthropic Claude or OpenAI GPT-4
        
        return {
            'analysis': 'LLM analysis placeholder',
            'confidence': 0.85
        }


# ============================================================================
# HELPER CLASSES
# ============================================================================

class Neo4jConnector:
    """Handles Neo4j database operations"""
    
    def __init__(self, uri: str, auth: Tuple[str, str]):
        self.uri = uri
        self.auth = auth
        # from neo4j import AsyncGraphDatabase
        # self.driver = AsyncGraphDatabase.driver(uri, auth=auth)
    
    async def execute_cypher_file(self, cypher_file: Path):
        """Execute Cypher statements from file"""
        with open(cypher_file, 'r') as f:
            statements = f.read().split('\n\n')
        
        # Execute each statement
        # In production, implement proper error handling and batching
        print(f"Would execute {len(statements)} Cypher statements")


class ConflictDetector:
    """Detects conflicts and discrepancies between documents"""
    
    def __init__(self, analyzer: DistributedDocumentAnalyzer):
        self.analyzer = analyzer
    
    async def detect_conflicts(self) -> List[Dict]:
        """Detect potential conflicts across documents"""
        
        conflicts = []
        
        # Look for contradictory statements
        # Look for inconsistent data
        # Look for incompatible requirements
        
        return conflicts


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def main():
    """Main execution function"""
    
    from dotenv import load_dotenv
    load_dotenv()
    
    # Configuration from environment variables
    SOURCE_DIRECTORY = os.getenv(
        'SOURCE_DIRECTORY',
        r"C:\Users\Gavin\Desktop\sector_prop\docs"
    )
    
    # Initialize analyzer
    analyzer = DistributedDocumentAnalyzer(
        source_directory=SOURCE_DIRECTORY,
        llm_provider=os.getenv('LLM_PROVIDER', 'claude'),
        neo4j_uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
        neo4j_auth=(
            os.getenv('NEO4J_USERNAME', 'neo4j'),
            os.getenv('NEO4J_PASSWORD', 'password')
        ),
        neo4j_database=os.getenv('NEO4J_DATABASE', 'neo4j'),
        pgvector_config={
            'host': os.getenv('PGVECTOR_HOST', 'localhost'),
            'port': int(os.getenv('PGVECTOR_PORT', 5432)),
            'database': os.getenv('PGVECTOR_DATABASE', 'document_analysis'),
            'user': os.getenv('PGVECTOR_USERNAME', 'postgres'),
            'password': os.getenv('PGVECTOR_PASSWORD', 'password')
        }
    )
    
    # Run analysis
    results = await analyzer.run_full_analysis()
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"\nResults saved to: {SOURCE_DIRECTORY}/analysis_reports/")
    print(f"Neo4j Cypher file: {SOURCE_DIRECTORY}/knowledge_graph.cypher")
    print("\nTo load into Neo4j:")
    print("  1. Start Neo4j Desktop or Server")
    print("  2. Run: cypher-shell < knowledge_graph.cypher")
    print("  3. Open Neo4j Browser to visualize the graph")
    

if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())