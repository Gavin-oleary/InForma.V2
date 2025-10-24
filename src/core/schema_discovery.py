"""
LLM-Driven Corpus Schema Discovery
Analyzes corpus to automatically discover and generate taxonomy, schema, and ontology
"""

from typing import Dict, List, Set, Tuple, Any
from dataclasses import dataclass, field
from collections import defaultdict, Counter
from datetime import datetime
import json
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredSchema:
    """Represents discovered schema from corpus analysis"""
    
    # Core taxonomy
    entity_types: Dict[str, Dict] = field(default_factory=dict)
    departments: Dict[str, Dict] = field(default_factory=dict)
    document_types: Dict[str, Dict] = field(default_factory=dict)
    
    # Relationship patterns
    relationship_patterns: Dict[str, Dict] = field(default_factory=dict)
    
    # Domain terminology
    domain_terms: Set[str] = field(default_factory=set)
    acronyms: Dict[str, str] = field(default_factory=dict)
    
    # Document ID patterns
    doc_id_patterns: List[str] = field(default_factory=list)
    
    # Metadata patterns
    metadata_patterns: Dict[str, str] = field(default_factory=dict)
    
    # Confidence scores
    discovery_confidence: float = 0.0
    iteration: int = 0


class CorpusSchemaDiscovery:
    """
    Discovers schema, taxonomy, and structure from unstructured document corpus
    Uses LLM to analyze patterns and generate intelligent artifacts
    """
    
    def __init__(self, analyzer, llm_caller, corpus_knowledge=None):
        self.analyzer = analyzer
        self.llm_caller = llm_caller
        self.corpus_knowledge = corpus_knowledge  # From phase 02 interactive engagement
        self.schema = DiscoveredSchema()
        self.raw_samples = []
    
    async def discover_schema_from_corpus(
        self,
        sample_size: int = 50,
        depth: str = 'comprehensive'  # 'quick', 'moderate', 'comprehensive'
    ) -> DiscoveredSchema:
        """
        Main entry point for schema discovery
        
        Process:
        1. Sample documents from corpus
        2. Extract patterns (filenames, structure, content)
        3. LLM analysis to identify taxonomy
        4. Generate structured schema
        5. Validate and refine
        """
        
        print(f"\n{'='*80}")
        print("CORPUS SCHEMA DISCOVERY")
        print(f"{'='*80}")
        print(f"Analyzing corpus to discover taxonomy and structure...")
        print(f"Sample size: {sample_size} documents")
        print(f"Depth: {depth}")
        print()
        
        # Step 1: Collect representative samples
        print("Step 1: Collecting representative document samples...")
        samples = self._collect_representative_samples(sample_size)
        self.raw_samples = samples
        print(f"  ✓ Collected {len(samples)} samples")
        
        # Step 2: Fast pattern extraction (no LLM)
        print("\nStep 2: Extracting patterns from filenames and structure...")
        filename_patterns = self._extract_filename_patterns(samples)
        structure_patterns = self._extract_structure_patterns(samples)
        print(f"  ✓ Found {len(filename_patterns['doc_id_patterns'])} document ID patterns")
        print(f"  ✓ Found {len(filename_patterns['prefixes'])} filename prefixes")
        
        # Step 3: Content-based pattern extraction
        print("\nStep 3: Analyzing content patterns...")
        content_patterns = self._extract_content_patterns(samples)
        print(f"  ✓ Identified {len(content_patterns['potential_entities'])} potential entity types")
        print(f"  ✓ Found {len(content_patterns['acronyms'])} acronyms")
        
        # Step 4: LLM-based taxonomy generation (BATCHED)
        print("\nStep 4: LLM analysis for taxonomy generation (batched)...")
        taxonomy = await self._generate_taxonomy_with_llm(
            samples,
            filename_patterns,
            content_patterns,
            depth
        )
        print(f"  ✓ Generated taxonomy with {len(taxonomy.get('departments', {}))} departments")
        print(f"  ✓ Generated taxonomy with {len(taxonomy.get('document_types', {}))} document types")
        
        # Step 5: Relationship pattern discovery
        print("\nStep 5: Discovering relationship patterns...")
        relationships = await self._discover_relationship_patterns(samples)
        print(f"  ✓ Identified {len(relationships)} relationship patterns")
        
        # Step 6: Build final schema
        print("\nStep 6: Building comprehensive schema...")
        self.schema = self._build_schema(
            taxonomy,
            filename_patterns,
            content_patterns,
            relationships
        )
        self.schema.iteration = 1
        print(f"  ✓ Schema generated (confidence: {self.schema.discovery_confidence:.2f})")
        
        return self.schema
    
    def _collect_representative_samples(self, sample_size: int) -> List[Dict]:
        """
        Collect representative sample of documents from corpus
        Stratified sampling to ensure diversity
        """
        
        documents = list(self.analyzer.documents.values())
        
        if len(documents) <= sample_size:
            # Use all documents
            samples = documents
        else:
            # Stratified sampling by file type
            samples_by_type = defaultdict(list)
            for doc in documents:
                samples_by_type[doc.file_type].append(doc)
            
            # Take proportional samples from each type
            samples = []
            per_type = max(1, sample_size // len(samples_by_type))
            
            for file_type, docs in samples_by_type.items():
                type_samples = docs[:per_type]
                samples.extend(type_samples)
            
            # Fill remaining slots with random docs
            if len(samples) < sample_size:
                remaining = [d for d in documents if d not in samples]
                samples.extend(remaining[:sample_size - len(samples)])
        
        return samples
    
    def _extract_filename_patterns(self, samples: List) -> Dict:
        """
        Extract patterns from filenames (no LLM needed)
        
        Identifies:
        - Document ID patterns (e.g., WI-A-1234)
        - Prefixes and suffixes
        - Department codes
        - Version/revision patterns
        """
        
        patterns = {
            'doc_id_patterns': [],
            'prefixes': Counter(),
            'suffixes': Counter(),
            'department_codes': Counter(),
            'version_patterns': []
        }
        
        for doc in samples:
            filename = doc.filename
            
            # Extract common patterns
            # Pattern 1: PREFIX-CODE-NUMBER-SUFFIX
            match = re.match(r'^([A-Z]+)-([A-Z])-(\d+)-?([A-Z]*)', filename)
            if match:
                prefix, code, number, suffix = match.groups()
                patterns['prefixes'][prefix] += 1
                patterns['department_codes'][code] += 1
                if suffix:
                    patterns['suffixes'][suffix] += 1
                
                pattern_str = f"{prefix}-{code}-NUM"
                if pattern_str not in patterns['doc_id_patterns']:
                    patterns['doc_id_patterns'].append(pattern_str)
            
            # Pattern 2: PREFIX-CODE-NUMBER
            match = re.match(r'^([A-Z]+)-([A-Z])-(\d+)', filename)
            if match:
                prefix, code, number = match.groups()
                patterns['prefixes'][prefix] += 1
                patterns['department_codes'][code] += 1
                
                pattern_str = f"{prefix}-{code}-NUM"
                if pattern_str not in patterns['doc_id_patterns']:
                    patterns['doc_id_patterns'].append(pattern_str)
            
            # Extract version patterns
            if re.search(r'v\d+|\bRev\s*[A-Z0-9]|\d+[a-z]$', filename, re.IGNORECASE):
                patterns['version_patterns'].append(filename)
        
        return patterns
    
    def _extract_structure_patterns(self, samples: List) -> Dict:
        """
        Extract structural patterns from documents
        - Section headings
        - Table structures
        - List formats
        """
        
        patterns = {
            'has_sections': 0,
            'has_tables': 0,
            'common_headings': Counter(),
            'avg_sections': 0
        }
        
        total_sections = 0
        for doc in samples:
            if doc.sections and len(doc.sections) > 0:
                patterns['has_sections'] += 1
                total_sections += len(doc.sections)
            
            # Check for table indicators
            if '|' in doc.content or 'TABLE' in doc.content.upper():
                patterns['has_tables'] += 1
            
            # Extract headings (lines ending with : or ALL CAPS)
            for line in doc.content.split('\n')[:50]:  # First 50 lines
                line = line.strip()
                if line.endswith(':') or (line.isupper() and 3 < len(line) < 50):
                    patterns['common_headings'][line] += 1
        
        if patterns['has_sections'] > 0:
            patterns['avg_sections'] = total_sections / patterns['has_sections']
        
        return patterns
    
    def _extract_content_patterns(self, samples: List) -> Dict:
        """
        Extract patterns from content (rule-based, no LLM)
        
        Identifies:
        - Common capitalized phrases (potential entities)
        - Acronyms
        - Requirement keywords (SHALL, MUST, etc.)
        - Cross-references
        """
        
        patterns = {
            'potential_entities': Counter(),
            'acronyms': {},
            'requirement_indicators': Counter(),
            'cross_references': []
        }
        
        requirement_keywords = ['shall', 'must', 'should', 'may', 'will']
        
        for doc in samples:
            content = doc.content[:5000]  # First 5K chars
            
            # Find acronyms (2-6 uppercase letters)
            acronyms = re.findall(r'\b([A-Z]{2,6})\b', content)
            for acronym in acronyms:
                if acronym not in patterns['acronyms']:
                    # Try to find definition nearby
                    match = re.search(
                        rf'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*\({acronym}\)',
                        content
                    )
                    if match:
                        patterns['acronyms'][acronym] = match.group(1)
                    else:
                        patterns['acronyms'][acronym] = None
            
            # Find capitalized phrases (2-4 words, potential entity names)
            cap_phrases = re.findall(
                r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b',
                content
            )
            for phrase in cap_phrases:
                if 3 < len(phrase) < 50:  # Reasonable length
                    patterns['potential_entities'][phrase] += 1
            
            # Count requirement keywords
            content_lower = content.lower()
            for keyword in requirement_keywords:
                count = len(re.findall(rf'\b{keyword}\b', content_lower))
                patterns['requirement_indicators'][keyword] += count
            
            # Find cross-references (doc IDs)
            refs = re.findall(r'\b[A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?\b', content)
            patterns['cross_references'].extend(refs)
        
        return patterns
    
    async def _generate_taxonomy_with_llm(
        self,
        samples: List,
        filename_patterns: Dict,
        content_patterns: Dict,
        depth: str
    ) -> Dict:
        """
        Use LLM to analyze corpus and generate intelligent taxonomy
        BATCHED approach - analyze multiple documents in single call
        """
        
        # Build comprehensive prompt with all context
        batch_size = min(20, len(samples))
        
        # Create document summaries for LLM
        doc_summaries = []
        for i, doc in enumerate(samples[:batch_size], 1):
            doc_summaries.append({
                'id': i,
                'filename': doc.filename,
                'file_type': doc.file_type,
                'content_preview': doc.content[:1500],
                'has_sections': len(doc.sections) > 0,
                'section_count': len(doc.sections)
            })
        
        # Build pattern summary
        pattern_summary = {
            'filename_patterns': {
                'common_prefixes': [k for k, v in filename_patterns['prefixes'].most_common(10)],
                'department_codes': [k for k, v in filename_patterns['department_codes'].most_common(10)],
                'doc_id_patterns': filename_patterns['doc_id_patterns']
            },
            'content_patterns': {
                'top_entities': [k for k, v in content_patterns['potential_entities'].most_common(20)],
                'acronyms': {k: v for k, v in list(content_patterns['acronyms'].items())[:20] if v},
                'requirement_keywords': dict(content_patterns['requirement_indicators'])
            }
        }
        
        prompt = f"""You are analyzing a technical document corpus to discover its underlying taxonomy and structure. 

CORPUS SAMPLE ({len(doc_summaries)} documents):
{json.dumps(doc_summaries, indent=2)}

DETECTED PATTERNS:
{json.dumps(pattern_summary, indent=2)}

TASK:
Based on this corpus sample, generate a comprehensive taxonomy that includes:

1. **Departments/Organizations**: Identify all organizational units, departments, teams mentioned
   - Provide canonical name
   - List keyword variations/synonyms
   - Assign confidence weight to each keyword (0.0-1.0)

2. **Document Types**: Identify types of documents in this corpus
   - Canonical names (e.g., "WorkInstruction", "Manual", "Process")
   - Keywords and patterns
   - Confidence weights

3. **Entity Types**: What types of entities are commonly referenced?
   - People/Roles, Systems, Components, Standards, Requirements, etc.

4. **Relationship Types**: What relationships exist between documents?
   - REFERENCES, GOVERNS, IMPLEMENTS, SUPERSEDES, etc.
   - Indicators for each relationship type

5. **Domain Terminology**: Key domain-specific terms that are critical to understanding

Return ONLY valid JSON in this exact format:
{{
  "departments": {{
    "CanonicalName": {{
      "keywords": ["keyword1", "keyword2"],
      "confidence_weights": {{"keyword1": 0.9, "keyword2": 0.8}},
      "description": "Brief description"
    }}
  }},
  "document_types": {{
    "CanonicalName": {{
      "keywords": ["keyword1", "keyword2"],
      "filename_patterns": ["PREFIX-*"],
      "confidence_weights": {{"keyword1": 0.95}}
    }}
  }},
  "entity_types": ["Person", "System", "Component", "Standard", "Requirement"],
  "relationship_types": {{
    "REFERENCES": {{
      "indicators": ["see document", "refer to", "as specified in"],
      "confidence_threshold": 0.8
    }}
  }},
  "domain_terms": ["term1", "term2"],
  "confidence": 0.85
}}

Be specific and base your taxonomy on the actual corpus content, not generic assumptions."""

        try:
            # Call LLM (batched)
            response = await self.llm_caller._call_claude(
                prompt,
                max_tokens=4096
            )
            
            # Parse response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                taxonomy = json.loads(json_match.group())
                return taxonomy
            else:
                logger.warning("No valid JSON found in LLM taxonomy response")
                return self._generate_fallback_taxonomy(
                    filename_patterns,
                    content_patterns
                )
        
        except Exception as e:
            logger.error(f"LLM taxonomy generation failed: {e}")
            return self._generate_fallback_taxonomy(
                filename_patterns,
                content_patterns
            )
    
    def _generate_fallback_taxonomy(
        self,
        filename_patterns: Dict,
        content_patterns: Dict
    ) -> Dict:
        """
        Generate basic taxonomy from patterns if LLM fails
        """
        
        taxonomy = {
            'departments': {},
            'document_types': {},
            'entity_types': ['Organization', 'System', 'Requirement', 'Standard'],
            'relationship_types': {
                'REFERENCES': {
                    'indicators': ['see', 'refer', 'reference'],
                    'confidence_threshold': 0.8
                }
            },
            'domain_terms': [],
            'confidence': 0.50  # Lower confidence for fallback
        }
        
        # Derive departments from filename codes
        for code, count in filename_patterns['department_codes'].most_common(10):
            dept_name = f"Department_{code}"
            taxonomy['departments'][dept_name] = {
                'keywords': [code.lower(), dept_name.lower()],
                'confidence_weights': {code.lower(): 0.8},
                'description': f'Derived from filename code {code}'
            }
        
        # Derive document types from prefixes
        for prefix, count in filename_patterns['prefixes'].most_common(10):
            doc_type = f"Type_{prefix}"
            taxonomy['document_types'][doc_type] = {
                'keywords': [prefix.lower()],
                'filename_patterns': [f"{prefix}-*"],
                'confidence_weights': {prefix.lower(): 0.9}
            }
        
        # Add top entity candidates
        for entity, count in content_patterns['potential_entities'].most_common(20):
            if count >= 3:  # Appears in multiple docs
                taxonomy['domain_terms'].append(entity)
        
        return taxonomy
    
    async def _discover_relationship_patterns(self, samples: List) -> Dict:
        """
        Discover relationship patterns between documents
        Uses smaller LLM batch to identify relationship indicators
        """
        
        # Sample pairs of documents that might be related
        relationships = {
            'REFERENCES': {
                'indicators': ['see document', 'refer to', 'reference:', 'as specified in'],
                'confidence_threshold': 0.9,
                'direction': 'directional'
            },
            'RELATED_TO': {
                'indicators': ['related to', 'associated with', 'in conjunction with'],
                'confidence_threshold': 0.7,
                'direction': 'bidirectional'
            },
            'SUPERSEDES': {
                'indicators': ['supersedes', 'replaces', 'obsoletes', 'revision of'],
                'confidence_threshold': 0.95,
                'direction': 'directional'
            },
            'GOVERNS': {
                'indicators': ['shall comply with', 'governed by', 'in accordance with', 'per'],
                'confidence_threshold': 0.85,
                'direction': 'directional'
            },
            'IMPLEMENTS': {
                'indicators': ['implements', 'implementation of', 'based on'],
                'confidence_threshold': 0.80,
                'direction': 'directional'
            }
        }
        
        # TODO: Use LLM to refine these patterns based on actual corpus
        # For now, return default patterns
        
        return relationships
    
    def _build_schema(
        self,
        taxonomy: Dict,
        filename_patterns: Dict,
        content_patterns: Dict,
        relationships: Dict
    ) -> DiscoveredSchema:
        """
        Build final DiscoveredSchema object from all components
        """
        
        schema = DiscoveredSchema()
        
        # Populate departments
        schema.departments = taxonomy.get('departments', {})
        
        # Populate document types
        schema.document_types = taxonomy.get('document_types', {})
        
        # Populate entity types (simplified for now)
        entity_types_list = taxonomy.get('entity_types', [])
        for etype in entity_types_list:
            schema.entity_types[etype] = {
                'keywords': [etype.lower()],
                'confidence_weights': {etype.lower(): 0.75}
            }
        
        # Populate relationships
        schema.relationship_patterns = relationships
        
        # Populate domain terms
        schema.domain_terms = set(taxonomy.get('domain_terms', []))
        
        # Populate acronyms
        schema.acronyms = content_patterns.get('acronyms', {})
        
        # Populate doc ID patterns
        schema.doc_id_patterns = filename_patterns.get('doc_id_patterns', [])
        
        # Set confidence
        schema.discovery_confidence = taxonomy.get('confidence', 0.75)
        
        return schema
    
    def export_schema_to_file(self, output_path: str):
        """Export discovered schema to JSON file for reuse"""
        
        schema_dict = {
            'departments': self.schema.departments,
            'document_types': self.schema.document_types,
            'entity_types': self.schema.entity_types,
            'relationship_patterns': self.schema.relationship_patterns,
            'domain_terms': list(self.schema.domain_terms),
            'acronyms': self.schema.acronyms,
            'doc_id_patterns': self.schema.doc_id_patterns,
            'metadata': {
                'discovery_confidence': self.schema.discovery_confidence,
                'iteration': self.schema.iteration,
                'generated_at': datetime.now().isoformat()
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(schema_dict, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Schema exported to: {output_path}")
    
    def get_taxonomy_for_extraction(self) -> Dict:
        """
        Get taxonomy in format suitable for entity extraction
        Compatible with existing extraction code
        """
        
        return {
            'DEPARTMENTS': self.schema.departments,
            'DOCUMENT_TYPES': self.schema.document_types,
            'ENTITY_TYPES': self.schema.entity_types,
            'RELATIONSHIP_PATTERNS': self.schema.relationship_patterns
        }

