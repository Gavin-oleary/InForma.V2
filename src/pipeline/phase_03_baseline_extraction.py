"""
Phase 03: Baseline Entity Extraction
- Fast, rule-based entity extraction (no LLM)
- Filename metadata extraction
- Keyword matching against discovered taxonomy
- Pattern-based extraction (document IDs, references)
- Confidence scoring with provenance tracking

This phase provides instant results without LLM costs.
"""

import asyncio
import logging
from pathlib import Path
import sys
import re

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.confidence_calculator import ConfidenceCalculator
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def extract_document_metadata(documents, schema):
    """Extract metadata from filename and content to populate document fields"""
    
    for doc_id, doc in documents.items():
        content_lower = doc.content[:5000].lower()
        filename_lower = doc.filename.lower()
        
        # Extract department from schema matching
        if not doc.department:
            for dept_name, dept_data in schema.departments.items():
                keywords = dept_data.get('keywords', [dept_name.lower()])
                
                # Check filename first
                for keyword in keywords:
                    if keyword.lower() in filename_lower:
                        doc.department = dept_name
                        break
                
                # Then check content
                if not doc.department:
                    for keyword in keywords:
                        if keyword.lower() in content_lower:
                            doc.department = dept_name
                            break
                
                if doc.department:
                    break
        
        # Extract doc_type from schema matching
        if not doc.doc_type:
            for doc_type_name, type_data in schema.document_types.items():
                keywords = type_data.get('keywords', [doc_type_name.lower()])
                
                # Check filename first
                for keyword in keywords:
                    if keyword.lower() in filename_lower:
                        doc.doc_type = doc_type_name
                        break
                
                # Then check content
                if not doc.doc_type:
                    for keyword in keywords:
                        if keyword.lower() in content_lower:
                            doc.doc_type = doc_type_name
                            break
                
                if doc.doc_type:
                    break
        
        # Extract document number from filename
        if not doc.doc_number:
            # Pattern: PREFIX-CODE-NUMBER or PREFIX-NUMBER
            match = re.search(r'([A-Z]{1,6}-[A-Z]?-?\d{2,6}[a-zA-Z]?)', doc.filename, re.I)
            if match:
                doc.doc_number = match.group(1).upper()
        
        # Extract revision - improved patterns
        if not doc.revision:
            # Pattern 1: Filename with "REV C", "Rev: A", "Rev. B", "Rev_A", "_revA"
            rev_patterns = [
                r'\brev[\.:\s_-]+([a-z]|\d{1,2})\b',  # REV C, Rev: A, Rev. B, Rev_A, Rev-C
                r'_rev([a-z]|\d{1,2})\b',              # _revA
                r'\brevision[\.:\s_-]+([a-z]|\d{1,2})\b'  # Revision A, Revision: 1
            ]
            
            for pattern in rev_patterns:
                match = re.search(pattern, filename_lower)
                if match:
                    doc.revision = match.group(1).upper()
                    break
            
            # Pattern 2: Content (if not found in filename)
            if not doc.revision:
                rev_match = re.search(r'\brev(?:ision)?[\.:\s]+([a-z]|\d{1,2})\b', content_lower[:3000])
                if rev_match:
                    doc.revision = rev_match.group(1).upper()


async def extract_baseline_entities(documents, schema, confidence_calc):
    """Extract entities using baseline methods (no LLM)"""
    
    total_entities = 0
    
    for doc_id, doc in documents.items():
        entities = []
        seen_entities = set()
        
        # Strategy 1: Filename metadata (highest confidence)
        if doc.department:
            confidence, provenance = confidence_calc.calculate_confidence(
                entity_text=doc.department,
                extraction_method='filename',
                document_content=doc.content
            )
            entities.append({
                'type': 'department',
                'text': doc.department,
                'confidence': confidence,
                'source': 'filename',
                'provenance': provenance
            })
            seen_entities.add(('department', doc.department.lower()))
        
        if doc.doc_type:
            confidence, provenance = confidence_calc.calculate_confidence(
                entity_text=doc.doc_type,
                extraction_method='filename',
                document_content=doc.content
            )
            entities.append({
                'type': 'document_type',
                'text': doc.doc_type,
                'confidence': confidence,
                'source': 'filename',
                'provenance': provenance
            })
            seen_entities.add(('document_type', doc.doc_type.lower()))
        
        # Strategy 2: Keyword matching against schema
        content_sample = doc.content[:5000].lower()
        
        # Match departments
        for dept_name, dept_data in schema.departments.items():
            keywords = dept_data.get('keywords', [dept_name.lower()])
            
            for keyword in keywords:
                if keyword in content_sample:
                    entity_key = ('department', dept_name.lower())
                    if entity_key not in seen_entities:
                        seen_entities.add(entity_key)
                        
                        confidence, provenance = confidence_calc.calculate_confidence(
                            entity_text=dept_name,
                            extraction_method='keyword_match',
                            document_content=doc.content,
                            taxonomy=schema.departments
                        )
                        
                        entities.append({
                            'type': 'department',
                            'text': dept_name,
                            'confidence': confidence,
                            'source': 'keyword_match',
                            'matched_keyword': keyword,
                            'provenance': provenance
                        })
                        break
        
        # Match document types
        for doc_type_name, type_data in schema.document_types.items():
            keywords = type_data.get('keywords', [doc_type_name.lower()])
            
            for keyword in keywords:
                if keyword in content_sample:
                    entity_key = ('document_type', doc_type_name.lower())
                    if entity_key not in seen_entities:
                        seen_entities.add(entity_key)
                        
                        confidence, provenance = confidence_calc.calculate_confidence(
                            entity_text=doc_type_name,
                            extraction_method='keyword_match',
                            document_content=doc.content,
                            taxonomy=schema.document_types
                        )
                        
                        entities.append({
                            'type': 'document_type',
                            'text': doc_type_name,
                            'confidence': confidence,
                            'source': 'keyword_match',
                            'matched_keyword': keyword,
                            'provenance': provenance
                        })
                        break
        
        # Strategy 3: Pattern-based extraction (document cross-references)
        id_pattern = r'\b[A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?\b'
        doc_ids_found = re.findall(id_pattern, doc.content[:5000])
        
        for doc_ref in set(doc_ids_found):
            # Skip if it's the document's own ID
            if doc_ref.upper() in doc.filename.upper():
                continue
            
            entity_key = ('document_reference', doc_ref.lower())
            if entity_key not in seen_entities:
                seen_entities.add(entity_key)
                
                confidence, provenance = confidence_calc.calculate_confidence(
                    entity_text=doc_ref,
                    extraction_method='pattern_match',
                    document_content=doc.content,
                    pattern=id_pattern
                )
                
                entities.append({
                    'type': 'document_reference',
                    'text': doc_ref,
                    'confidence': confidence,
                    'source': 'pattern_match',
                    'provenance': provenance
                })
                
                # Add to document references list
                if doc_ref not in doc.references:
                    doc.references.append(doc_ref)
        
        doc.entities = entities
        total_entities += len(entities)
    
    return total_entities


async def run_baseline_extraction(
    output_directory: str,
    force_rerun: bool = False
):
    """
    Run baseline entity extraction phase
    
    Args:
        output_directory: Path to output directory
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing", "01_schema_discovery"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("03_baseline_extraction") and not force_rerun:
        logger.info("Baseline extraction phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("03_baseline_extraction")
    
    print(f"\n{'='*80}")
    print("PHASE 03: BASELINE ENTITY EXTRACTION")
    print(f"{'='*80}")
    print("Extraction methods: filename, keyword_match, pattern_match")
    print("LLM calls: 0 (baseline only)")
    print()
    
    state_manager.mark_phase_started("03_baseline_extraction")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        documents = state_manager.load_checkpoint("documents")
        schema = state_manager.load_checkpoint("schema")
        
        if documents is None or schema is None:
            raise RuntimeError("Required checkpoints not found")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        print(f"  ✓ Loaded schema with {len(schema.departments)} departments")
        
        # Extract document metadata (populate doc.department, doc.doc_type, etc.)
        print("\nExtracting document metadata from filenames and content...")
        extract_document_metadata(documents, schema)
        
        # Count populated fields
        docs_with_dept = sum(1 for doc in documents.values() if doc.department)
        docs_with_type = sum(1 for doc in documents.values() if doc.doc_type)
        docs_with_number = sum(1 for doc in documents.values() if doc.doc_number)
        docs_with_revision = sum(1 for doc in documents.values() if doc.revision)
        
        print(f"  ✓ Department: {docs_with_dept}/{len(documents)} documents")
        print(f"  ✓ Doc Type: {docs_with_type}/{len(documents)} documents")
        print(f"  ✓ Doc Number: {docs_with_number}/{len(documents)} documents")
        print(f"  ✓ Revision: {docs_with_revision}/{len(documents)} documents")
        
        # Initialize confidence calculator
        confidence_calc = ConfidenceCalculator()
        
        # Run extraction
        print("\nExtracting baseline entities...")
        total_entities = await extract_baseline_entities(documents, schema, confidence_calc)
        
        print(f"  ✓ Extracted {total_entities} entities")
        
        # Calculate statistics
        docs_with_entities = sum(1 for doc in documents.values() if len(doc.entities) > 0)
        avg_entities_per_doc = total_entities / len(documents) if documents else 0
        
        extraction_by_source = {}
        all_confidences = []
        
        for doc in documents.values():
            for entity in doc.entities:
                source = entity.get('source', 'unknown')
                extraction_by_source[source] = extraction_by_source.get(source, 0) + 1
                all_confidences.append(entity.get('confidence', 0.0))
        
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        print(f"\nExtraction Statistics:")
        if len(documents) > 0:
            print(f"  Documents with entities: {docs_with_entities}/{len(documents)} ({docs_with_entities/len(documents)*100:.1f}%)")
            print(f"  Avg entities per document: {avg_entities_per_doc:.1f}")
            print(f"  Avg confidence: {avg_confidence:.3f}")
            if total_entities > 0:
                print(f"\n  By extraction method:")
                for method, count in sorted(extraction_by_source.items(), key=lambda x: x[1], reverse=True):
                    print(f"    {method}: {count} ({count/total_entities*100:.1f}%)")
        else:
            print(f"  Documents with entities: 0/0 (0.0%)")
            print(f"  No documents to analyze")
        
        # Save checkpoint
        state_manager.save_checkpoint("documents_with_baseline", documents)
        state_manager.save_checkpoint("confidence_calculator", confidence_calc)
        
        # Update metrics
        metrics.total_entities_extracted = total_entities
        metrics.documents_processed = len(documents)
        metrics.avg_entities_per_doc = avg_entities_per_doc
        metrics.avg_confidence_score = avg_confidence
        metrics.extraction_coverage = docs_with_entities / len(documents) if len(documents) > 0 else 0.0
        
        for method, count in extraction_by_source.items():
            metrics.log_entity_extraction(method, count)
        
        metrics.end_phase("03_baseline_extraction")
        
        # Save metrics
        metrics_path = output_dir / "03_baseline_extraction_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'total_entities': total_entities,
            'docs_with_entities': docs_with_entities,
            'avg_entities_per_doc': avg_entities_per_doc,
            'avg_confidence': avg_confidence,
            'extraction_by_source': extraction_by_source
        }
        
        state_manager.mark_phase_completed("03_baseline_extraction", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 03 COMPLETE")
        print(f"{'='*80}")
        print(f"Entities extracted: {total_entities}")
        print(f"Coverage: {docs_with_entities/len(documents)*100:.1f}%")
        print(f"Average confidence: {avg_confidence:.3f}")
        print(f"Processing time: {metrics.phase_timings.get('03_baseline_extraction', 0):.1f}s")
        print(f"\nNext phase: 04_llm_enrichment.py (optional - adds LLM-discovered entities)")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Baseline extraction phase failed: {e}", exc_info=True)
        metrics.end_phase("03_baseline_extraction")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 03: Baseline Entity Extraction")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_baseline_extraction(
        output_directory=args.output_directory,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

