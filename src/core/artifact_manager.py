"""
Artifact Manager for Corpus Knowledge Artifacts
Creates and manages master index, taxonomy, ontology, and other artifacts
that improve system performance and understanding
"""

from typing import Dict, List, Set, Any, Optional
from dataclasses import dataclass, field
from pathlib import Path
from collections import defaultdict, Counter
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class MasterIndex:
    """
    Master index of all documents, entities, and relationships
    Optimized for fast lookup and retrieval
    """
    
    # Document index
    documents_by_id: Dict[str, Dict] = field(default_factory=dict)
    documents_by_type: Dict[str, List[str]] = field(default_factory=dict)
    documents_by_department: Dict[str, List[str]] = field(default_factory=dict)
    
    # Entity index
    entities_by_type: Dict[str, Set[str]] = field(default_factory=dict)
    entities_by_document: Dict[str, List[str]] = field(default_factory=dict)
    entity_frequency: Dict[str, int] = field(default_factory=dict)
    
    # Relationship index
    relationships_by_type: Dict[str, List[Dict]] = field(default_factory=dict)
    document_connections: Dict[str, Set[str]] = field(default_factory=dict)
    
    # Term index (for fast keyword search)
    term_to_documents: Dict[str, Set[str]] = field(default_factory=dict)
    
    # Metadata
    total_documents: int = 0
    total_entities: int = 0
    total_relationships: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class HierarchicalOntology:
    """
    Hierarchical ontology showing relationships between concepts
    """
    
    # Concept hierarchy
    root_concepts: List[str] = field(default_factory=list)
    concept_tree: Dict[str, List[str]] = field(default_factory=dict)  # parent -> children
    concept_properties: Dict[str, Dict] = field(default_factory=dict)
    
    # Relationship types hierarchy
    relationship_hierarchy: Dict[str, List[str]] = field(default_factory=dict)
    
    # Domain rules
    inference_rules: List[Dict] = field(default_factory=list)
    validation_rules: List[Dict] = field(default_factory=list)


class ArtifactManager:
    """
    Manages creation and maintenance of corpus knowledge artifacts
    These artifacts improve retrieval, understanding, and enrichment
    """
    
    def __init__(self, analyzer, schema_discovery, output_dir: Path):
        self.analyzer = analyzer
        self.schema_discovery = schema_discovery
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Artifacts
        self.master_index: Optional[MasterIndex] = None
        self.ontology: Optional[HierarchicalOntology] = None
        self.glossary: Dict[str, str] = {}
        self.document_map: Dict[str, Any] = {}
    
    async def create_all_artifacts(self, metrics=None):
        """
        Create all corpus knowledge artifacts
        
        Artifacts created:
        1. Master Index - Fast lookup of everything
        2. Hierarchical Ontology - Concept relationships
        3. Domain Glossary - Term definitions
        4. Document Map - Visual map of document relationships
        5. Quality Report - Data quality assessment
        """
        
        print(f"\n{'='*80}")
        print("CREATING CORPUS KNOWLEDGE ARTIFACTS")
        print(f"{'='*80}\n")
        
        # 1. Master Index
        print("Creating Master Index...")
        self.master_index = await self._create_master_index()
        self._save_artifact('master_index.json', self.master_index)
        if metrics:
            metrics.log_artifact_created('master_index')
        print(f"  ✓ Master Index: {self.master_index.total_documents} docs, "
              f"{self.master_index.total_entities} entities, "
              f"{self.master_index.total_relationships} relationships")
        
        # 2. Hierarchical Ontology
        print("\nCreating Hierarchical Ontology...")
        self.ontology = await self._create_ontology()
        self._save_artifact('ontology.json', self.ontology)
        if metrics:
            metrics.log_artifact_created('hierarchical_ontology')
        print(f"  ✓ Ontology: {len(self.ontology.root_concepts)} root concepts, "
              f"{len(self.ontology.concept_tree)} relationships")
        
        # 3. Domain Glossary
        print("\nCreating Domain Glossary...")
        self.glossary = await self._create_glossary()
        self._save_artifact('glossary.json', {'terms': self.glossary})
        if metrics:
            metrics.log_artifact_created('domain_glossary')
        print(f"  ✓ Glossary: {len(self.glossary)} terms defined")
        
        # 4. Document Map
        print("\nCreating Document Relationship Map...")
        self.document_map = await self._create_document_map()
        self._save_artifact('document_map.json', self.document_map)
        if metrics:
            metrics.log_artifact_created('document_map')
        print(f"  ✓ Document Map: {len(self.document_map.get('nodes', []))} nodes")
        
        # 5. Quality Report
        print("\nCreating Data Quality Report...")
        quality_report = await self._create_quality_report()
        self._save_artifact('quality_report.json', quality_report)
        if metrics:
            metrics.log_artifact_created('quality_report')
        print(f"  ✓ Quality Report: Overall score {quality_report.get('overall_score', 0):.2f}")
        
        # 6. Enrichment Guide
        print("\nCreating Enrichment Guide...")
        enrichment_guide = await self._create_enrichment_guide()
        self._save_artifact('enrichment_guide.json', enrichment_guide)
        if metrics:
            metrics.log_artifact_created('enrichment_guide')
        print(f"  ✓ Enrichment Guide: {len(enrichment_guide.get('recommendations', []))} recommendations")
        
        print(f"\n{'='*80}")
        print(f"All artifacts saved to: {self.output_dir}")
        print(f"{'='*80}\n")
    
    async def _create_master_index(self) -> MasterIndex:
        """
        Create comprehensive master index
        Optimized for fast lookups across all dimensions
        """
        
        index = MasterIndex()
        
        # Index documents
        for doc_id, doc in self.analyzer.documents.items():
            # Document metadata
            index.documents_by_id[doc_id] = {
                'filename': doc.filename,
                'path': doc.path,
                'type': doc.file_type,
                'department': doc.department,
                'doc_type': doc.doc_type,
                'entities': len(doc.entities),
                'sections': len(doc.sections)
            }
            
            # Index by type
            if doc.doc_type:
                if doc.doc_type not in index.documents_by_type:
                    index.documents_by_type[doc.doc_type] = []
                index.documents_by_type[doc.doc_type].append(doc_id)
            
            # Index by department
            if doc.department:
                if doc.department not in index.documents_by_department:
                    index.documents_by_department[doc.department] = []
                index.documents_by_department[doc.department].append(doc_id)
            
            # Index entities from this document
            index.entities_by_document[doc_id] = []
            for entity in doc.entities:
                entity_text = entity.get('text', '').lower()
                entity_type = entity.get('type', 'unknown')
                
                # Track by type
                if entity_type not in index.entities_by_type:
                    index.entities_by_type[entity_type] = set()
                index.entities_by_type[entity_type].add(entity_text)
                
                # Track by document
                index.entities_by_document[doc_id].append(entity_text)
                
                # Track frequency
                index.entity_frequency[entity_text] = \
                    index.entity_frequency.get(entity_text, 0) + 1
            
            # Index terms from content (for keyword search)
            # Extract important terms (capitalized words, technical terms)
            import re
            terms = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', doc.content[:5000])
            for term in set(terms):
                term_lower = term.lower()
                if term_lower not in index.term_to_documents:
                    index.term_to_documents[term_lower] = set()
                index.term_to_documents[term_lower].add(doc_id)
        
        # Index relationships
        for rel in self.analyzer.relationships:
            rel_type = rel.relationship_type
            
            if rel_type not in index.relationships_by_type:
                index.relationships_by_type[rel_type] = []
            
            index.relationships_by_type[rel_type].append({
                'source': rel.source_id,
                'target': rel.target_id,
                'confidence': rel.confidence
            })
            
            # Track document connections
            if rel.source_id not in index.document_connections:
                index.document_connections[rel.source_id] = set()
            index.document_connections[rel.source_id].add(rel.target_id)
            
            # Bidirectional for undirected relationships
            if rel_type in ['RELATED_TO', 'SIMILAR_TO']:
                if rel.target_id not in index.document_connections:
                    index.document_connections[rel.target_id] = set()
                index.document_connections[rel.target_id].add(rel.source_id)
        
        # Set totals
        index.total_documents = len(self.analyzer.documents)
        index.total_entities = sum(len(ents) for ents in index.entities_by_document.values())
        index.total_relationships = len(self.analyzer.relationships)
        index.last_updated = datetime.now().isoformat()
        
        return index
    
    async def _create_ontology(self) -> HierarchicalOntology:
        """
        Create hierarchical ontology from discovered schema and relationships
        """
        
        ontology = HierarchicalOntology()
        schema = self.schema_discovery.schema
        
        # Build concept hierarchy from schema
        # Root concepts are top-level entity types
        ontology.root_concepts = ['Document', 'Entity', 'Relationship']
        
        # Document hierarchy
        ontology.concept_tree['Document'] = list(schema.document_types.keys())
        for doc_type in schema.document_types.keys():
            ontology.concept_properties[doc_type] = {
                'parent': 'Document',
                'type': 'document_type',
                'properties': schema.document_types[doc_type]
            }
        
        # Entity hierarchy
        ontology.concept_tree['Entity'] = list(schema.entity_types.keys())
        for entity_type in schema.entity_types.keys():
            ontology.concept_properties[entity_type] = {
                'parent': 'Entity',
                'type': 'entity_type'
            }
        
        # Add departments as entities
        if 'Organization' not in ontology.concept_tree:
            ontology.concept_tree['Entity'].append('Organization')
        ontology.concept_tree['Organization'] = list(schema.departments.keys())
        for dept in schema.departments.keys():
            ontology.concept_properties[dept] = {
                'parent': 'Organization',
                'type': 'department',
                'properties': schema.departments[dept]
            }
        
        # Relationship hierarchy
        ontology.concept_tree['Relationship'] = list(schema.relationship_patterns.keys())
        ontology.relationship_hierarchy = schema.relationship_patterns
        
        # Add inference rules based on relationships
        ontology.inference_rules = [
            {
                'rule': 'transitive_reference',
                'description': 'If A REFERENCES B and B REFERENCES C, then A indirectly references C',
                'relationships': ['REFERENCES']
            },
            {
                'rule': 'governance_hierarchy',
                'description': 'If A GOVERNS B and B GOVERNS C, then A governs C',
                'relationships': ['GOVERNS']
            },
            {
                'rule': 'implementation_chain',
                'description': 'If A IMPLEMENTS B and B is governed by C, then A must comply with C',
                'relationships': ['IMPLEMENTS', 'GOVERNS']
            }
        ]
        
        return ontology
    
    async def _create_glossary(self) -> Dict[str, str]:
        """
        Create domain glossary from acronyms and terminology
        Uses LLM to generate definitions
        """
        
        glossary = {}
        schema = self.schema_discovery.schema
        
        # Add acronyms with known definitions
        for acronym, definition in schema.acronyms.items():
            if definition:
                glossary[acronym] = definition
        
        # Add domain terms
        for term in list(schema.domain_terms)[:50]:  # Limit for now
            # Simple definition (could use LLM for better definitions)
            glossary[term] = f"Domain-specific term found in corpus: {term}"
        
        # Add key entity types
        for entity_type, props in schema.entity_types.items():
            if isinstance(props, dict):
                glossary[entity_type] = props.get('description', f'Entity type: {entity_type}')
        
        return glossary
    
    async def _create_document_map(self) -> Dict:
        """
        Create visual map of document relationships
        Format suitable for graph visualization (e.g., D3.js, Cytoscape)
        """
        
        doc_map = {
            'nodes': [],
            'edges': [],
            'clusters': [],
            'metadata': {
                'total_documents': len(self.analyzer.documents),
                'total_relationships': len(self.analyzer.relationships),
                'generated_at': datetime.now().isoformat()
            }
        }
        
        # Create nodes for each document
        for doc_id, doc in self.analyzer.documents.items():
            node = {
                'id': doc_id,
                'label': doc.filename,
                'type': doc.doc_type or 'unknown',
                'department': doc.department or 'unknown',
                'size': len(doc.entities),  # Node size based on entity count
                'metadata': {
                    'file_type': doc.file_type,
                    'sections': len(doc.sections),
                    'entities': len(doc.entities)
                }
            }
            doc_map['nodes'].append(node)
        
        # Create edges for relationships
        for rel in self.analyzer.relationships:
            edge = {
                'source': rel.source_id,
                'target': rel.target_id,
                'type': rel.relationship_type,
                'weight': rel.confidence,
                'bidirectional': rel.relationship_type in ['RELATED_TO', 'SIMILAR_TO']
            }
            doc_map['edges'].append(edge)
        
        # Add cluster information
        for cluster_id, doc_ids in self.analyzer.document_clusters.items():
            cluster = {
                'id': cluster_id,
                'documents': doc_ids,
                'size': len(doc_ids)
            }
            doc_map['clusters'].append(cluster)
        
        return doc_map
    
    async def _create_quality_report(self) -> Dict:
        """
        Assess data quality across corpus
        Identifies gaps, inconsistencies, and improvement opportunities
        """
        
        report = {
            'overall_score': 0.0,
            'dimensions': {},
            'issues': [],
            'recommendations': [],
            'generated_at': datetime.now().isoformat()
        }
        
        total_docs = len(self.analyzer.documents)
        
        # 1. Completeness - how many docs have metadata
        docs_with_dept = sum(1 for d in self.analyzer.documents.values() if d.department)
        docs_with_type = sum(1 for d in self.analyzer.documents.values() if d.doc_type)
        docs_with_entities = sum(1 for d in self.analyzer.documents.values() if d.entities)
        
        completeness_score = (
            (docs_with_dept / total_docs) * 0.3 +
            (docs_with_type / total_docs) * 0.3 +
            (docs_with_entities / total_docs) * 0.4
        )
        report['dimensions']['completeness'] = {
            'score': completeness_score,
            'details': {
                'docs_with_department': docs_with_dept,
                'docs_with_type': docs_with_type,
                'docs_with_entities': docs_with_entities
            }
        }
        
        # 2. Consistency - naming conventions, patterns
        filenames = [d.filename for d in self.analyzer.documents.values()]
        consistency_score = sum(
            1 for f in filenames 
            if any(p in f for p in self.schema_discovery.schema.doc_id_patterns)
        ) / total_docs if total_docs > 0 else 0
        
        report['dimensions']['consistency'] = {
            'score': consistency_score,
            'details': {
                'pattern_adherence': consistency_score,
                'identified_patterns': len(self.schema_discovery.schema.doc_id_patterns)
            }
        }
        
        # 3. Connectivity - how interconnected are documents
        docs_with_relationships = len(set(
            [rel.source_id for rel in self.analyzer.relationships] +
            [rel.target_id for rel in self.analyzer.relationships]
        ))
        connectivity_score = docs_with_relationships / total_docs if total_docs > 0 else 0
        
        report['dimensions']['connectivity'] = {
            'score': connectivity_score,
            'details': {
                'connected_documents': docs_with_relationships,
                'isolated_documents': total_docs - docs_with_relationships
            }
        }
        
        # 4. Richness - depth of entity extraction
        avg_entities_per_doc = sum(
            len(d.entities) for d in self.analyzer.documents.values()
        ) / total_docs if total_docs > 0 else 0
        
        richness_score = min(1.0, avg_entities_per_doc / 10.0)  # Target: 10 entities/doc
        
        report['dimensions']['richness'] = {
            'score': richness_score,
            'details': {
                'avg_entities_per_doc': avg_entities_per_doc,
                'total_entities': sum(len(d.entities) for d in self.analyzer.documents.values())
            }
        }
        
        # Overall score (weighted average)
        report['overall_score'] = (
            completeness_score * 0.3 +
            consistency_score * 0.2 +
            connectivity_score * 0.25 +
            richness_score * 0.25
        )
        
        # Identify issues
        if docs_with_dept < total_docs * 0.8:
            report['issues'].append({
                'severity': 'medium',
                'category': 'completeness',
                'description': f'{total_docs - docs_with_dept} documents missing department metadata',
                'affected_docs': total_docs - docs_with_dept
            })
        
        if connectivity_score < 0.5:
            report['issues'].append({
                'severity': 'high',
                'category': 'connectivity',
                'description': 'Low document connectivity - many isolated documents',
                'affected_docs': total_docs - docs_with_relationships
            })
        
        if avg_entities_per_doc < 5:
            report['issues'].append({
                'severity': 'medium',
                'category': 'richness',
                'description': 'Low entity extraction rate',
                'current': avg_entities_per_doc,
                'target': 10
            })
        
        # Generate recommendations
        report['recommendations'] = self._generate_quality_recommendations(report)
        
        return report
    
    def _generate_quality_recommendations(self, quality_report: Dict) -> List[Dict]:
        """Generate actionable recommendations based on quality report"""
        
        recommendations = []
        
        # Check each dimension
        for dimension, data in quality_report['dimensions'].items():
            score = data['score']
            
            if score < 0.7:
                if dimension == 'completeness':
                    recommendations.append({
                        'priority': 'high',
                        'category': 'metadata_enrichment',
                        'action': 'Run LLM enrichment on documents missing metadata',
                        'expected_improvement': '20-30% increase in completeness'
                    })
                elif dimension == 'connectivity':
                    recommendations.append({
                        'priority': 'high',
                        'category': 'relationship_discovery',
                        'action': 'Enhance cross-reference extraction and similarity matching',
                        'expected_improvement': '15-25% increase in connectivity'
                    })
                elif dimension == 'richness':
                    recommendations.append({
                        'priority': 'medium',
                        'category': 'entity_extraction',
                        'action': 'Expand taxonomy and run additional entity extraction passes',
                        'expected_improvement': '30-40% increase in entity count'
                    })
        
        return recommendations
    
    async def _create_enrichment_guide(self) -> Dict:
        """
        Create guide for data enrichment priorities
        Identifies which documents need attention
        """
        
        guide = {
            'high_priority_documents': [],
            'missing_metadata_documents': [],
            'low_entity_documents': [],
            'isolated_documents': [],
            'recommendations': []
        }
        
        # Find documents needing enrichment
        for doc_id, doc in self.analyzer.documents.items():
            priority_score = 0
            reasons = []
            
            # Missing department
            if not doc.department:
                priority_score += 3
                reasons.append('missing_department')
            
            # Missing doc type
            if not doc.doc_type:
                priority_score += 3
                reasons.append('missing_doc_type')
            
            # Low entity count
            if len(doc.entities) < 3:
                priority_score += 2
                reasons.append('low_entities')
            
            # No relationships
            doc_rels = [r for r in self.analyzer.relationships 
                       if r.source_id == doc_id or r.target_id == doc_id]
            if not doc_rels:
                priority_score += 2
                reasons.append('isolated')
            
            if priority_score >= 5:
                guide['high_priority_documents'].append({
                    'doc_id': doc_id,
                    'filename': doc.filename,
                    'priority_score': priority_score,
                    'reasons': reasons
                })
        
        # Sort by priority
        guide['high_priority_documents'].sort(
            key=lambda x: x['priority_score'], 
            reverse=True
        )
        
        return guide
    
    def _save_artifact(self, filename: str, data: Any):
        """Save artifact to file"""
        
        output_path = self.output_dir / filename
        
        # Convert dataclass to dict if needed
        if hasattr(data, '__dict__'):
            data_dict = self._dataclass_to_dict(data)
        else:
            data_dict = data
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data_dict, f, indent=2, ensure_ascii=False, default=str)
    
    def _dataclass_to_dict(self, obj: Any) -> Any:
        """Recursively convert dataclass to dict"""
        
        if hasattr(obj, '__dict__'):
            result = {}
            for key, value in obj.__dict__.items():
                if isinstance(value, set):
                    result[key] = list(value)
                elif isinstance(value, dict):
                    result[key] = {k: self._dataclass_to_dict(v) for k, v in value.items()}
                elif isinstance(value, list):
                    result[key] = [self._dataclass_to_dict(item) for item in value]
                elif hasattr(value, '__dict__'):
                    result[key] = self._dataclass_to_dict(value)
                else:
                    result[key] = value
            return result
        else:
            return obj
    
    def load_artifact(self, filename: str) -> Dict:
        """Load artifact from file"""
        
        artifact_path = self.output_dir / filename
        
        if not artifact_path.exists():
            logger.warning(f"Artifact not found: {artifact_path}")
            return {}
        
        with open(artifact_path, 'r', encoding='utf-8') as f:
            return json.load(f)

