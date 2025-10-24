"""
Phase 04: LLM Enrichment (Batched)
- Batched LLM entity extraction (10-20 docs per call)
- Enrich baseline entities with LLM-discovered entities
- Track LLM usage and costs
- ONLY batched calls (no single-document LLM calls)

This phase adds LLM-discovered entities while minimizing API costs through batching.
"""

import asyncio
import logging
from pathlib import Path
import sys
import json
import re

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.confidence_calculator import ConfidenceCalculator
from src.utils.metrics_tracker import AnalysisMetrics
from src.core.document_processor import DistributedDocumentAnalyzer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_llm_enrichment(
    output_directory: str,
    batch_size: int = 10,
    max_batches: int = None,
    force_rerun: bool = False
):
    """
    Run LLM enrichment phase
    
    Args:
        output_directory: Path to output directory
        batch_size: Number of documents per LLM batch call (default: 10)
        max_batches: Maximum number of batches to process (None = all)
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing", "01_schema_discovery", "03_baseline_extraction"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("04_llm_enrichment") and not force_rerun:
        logger.info("LLM enrichment phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("04_llm_enrichment")
    
    print(f"\n{'='*80}")
    print("PHASE 04: LLM ENRICHMENT (BATCHED)")
    print(f"{'='*80}")
    print(f"Batch size: {batch_size} documents per LLM call")
    print(f"Max batches: {max_batches or 'All'}")
    print()
    
    state_manager.mark_phase_started("04_llm_enrichment")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        documents = state_manager.load_checkpoint("documents_with_baseline")
        schema = state_manager.load_checkpoint("schema")
        confidence_calc = state_manager.load_checkpoint("confidence_calculator")
        corpus_knowledge = state_manager.load_checkpoint("corpus_knowledge")
        
        if documents is None or schema is None:
            raise RuntimeError("Required checkpoints not found")
        
        if confidence_calc is None:
            confidence_calc = ConfidenceCalculator()
        
        print(f"  ✓ Loaded {len(documents)} documents with baseline entities")
        
        # Create analyzer for LLM calls
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        
        # Prepare documents for batching
        doc_list = list(documents.values())
        total_docs = len(doc_list)
        total_batches = (total_docs + batch_size - 1) // batch_size
        
        if max_batches:
            total_batches = min(total_batches, max_batches)
        
        print(f"\nProcessing {total_batches} batches of ~{batch_size} documents each...")
        
        enriched_count = 0
        total_new_entities = 0
        
        # Get corpus context for enrichment
        corpus_context = ""
        if corpus_knowledge:
            corpus_context = f"""
CORPUS CONTEXT:
Purpose: {corpus_knowledge.corpus_purpose or 'Unknown'}
Domain: {corpus_knowledge.domain or 'Unknown'}
"""
        
        # Build taxonomy strings for LLM
        dept_list = ', '.join(list(schema.departments.keys())[:20])
        type_list = ', '.join(list(schema.document_types.keys()))
        
        # Process in batches (BATCHED LLM CALLS ONLY)
        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, total_docs)
            batch = doc_list[start_idx:end_idx]
            
            print(f"\n  Batch {batch_num + 1}/{total_batches} ({len(batch)} documents)... ", end='', flush=True)
            
            try:
                # Build batch prompt
                batch_docs_info = []
                for doc in batch:
                    batch_docs_info.append({
                        'filename': doc.filename,
                        'doc_id': doc.id,
                        'content_preview': doc.content[:2000],
                        'existing_entities': [e['text'] for e in doc.entities[:10]]
                    })
                
                docs_json = json.dumps(batch_docs_info, indent=2)
                
                prompt = f"""You are analyzing technical documents. Extract additional entities not already identified.

{corpus_context}

TAXONOMY:
- Departments: {dept_list}
- Document Types: {type_list}

DOCUMENTS:
{docs_json}

TASK:
For each document, identify entities that are NOT already in the existing_entities list.
Focus on: standards, requirements, technical terms, systems, components, people/roles.

Return JSON:
{{
  "doc_1": [
    {{"type": "standard", "text": "ISO-9001", "confidence": 0.85}},
    {{"type": "system", "text": "Quality Management System", "confidence": 0.80}}
  ],
  "doc_2": [...]
}}

Be selective - only add clearly relevant entities."""

                # Call LLM (batched)
                import time
                start_time = time.time()
                
                response = await analyzer._call_claude(prompt, max_tokens=3000)
                
                elapsed = time.time() - start_time
                
                # Estimate tokens (rough approximation)
                tokens_in = len(prompt) // 4
                tokens_out = len(response) // 4
                
                # Log LLM call
                metrics.log_llm_call(
                    tokens_in=tokens_in,
                    tokens_out=tokens_out,
                    is_batch=True
                )
                
                # Parse response
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    results_dict = json.loads(json_match.group())
                    
                    # Apply results to documents
                    for i, doc in enumerate(batch, 1):
                        doc_key = f"doc_{i}"
                        llm_entities = results_dict.get(doc_key, [])
                        
                        if llm_entities:
                            # Get existing entity keys
                            existing_keys = {(e['type'], e['text'].lower()) for e in doc.entities}
                            
                            # Add new LLM entities
                            for entity_data in llm_entities:
                                entity_text = entity_data.get('text')
                                entity_type = entity_data.get('type', 'unknown')
                                llm_confidence = entity_data.get('confidence', 0.85)
                                
                                entity_key = (entity_type, entity_text.lower())
                                if entity_key not in existing_keys:
                                    # Calculate final confidence with provenance
                                    confidence, provenance = confidence_calc.calculate_confidence(
                                        entity_text=entity_text,
                                        extraction_method='llm_batch',
                                        document_content=doc.content,
                                        existing_entities=doc.entities,
                                        taxonomy=schema.departments
                                    )
                                    
                                    doc.entities.append({
                                        'type': entity_type,
                                        'text': entity_text,
                                        'confidence': confidence,
                                        'source': 'llm_batch',
                                        'llm_confidence': llm_confidence,
                                        'provenance': provenance
                                    })
                                    
                                    total_new_entities += 1
                                    existing_keys.add(entity_key)
                            
                            if llm_entities:
                                enriched_count += 1
                
                print(f"✓ ({elapsed:.1f}s, {len(llm_entities if 'llm_entities' in locals() else [])} new entities)")
            
            except Exception as e:
                print(f"✗ FAILED: {e}")
                logger.warning(f"Batch {batch_num + 1} failed: {e}")
                metrics.log_llm_call(failed=True, is_batch=True)
                continue
        
        # Calculate final statistics
        docs_with_llm = sum(
            1 for doc in documents.values()
            if any(e.get('source') == 'llm_batch' for e in doc.entities)
        )
        
        total_entities = sum(len(doc.entities) for doc in documents.values())
        avg_entities = total_entities / len(documents) if documents else 0
        
        print(f"\nEnrichment Complete:")
        print(f"  Documents enriched: {enriched_count}/{total_docs}")
        print(f"  New entities added: {total_new_entities}")
        print(f"  Total entities now: {total_entities}")
        print(f"  Avg entities/doc: {avg_entities:.1f}")
        print(f"  LLM batch calls: {metrics.llm_batch_calls}")
        print(f"  LLM single calls: {metrics.llm_single_calls} (should be 0)")
        print(f"  Estimated cost: ${metrics.llm_cost_estimate:.2f}")
        
        # Save checkpoint
        state_manager.save_checkpoint("documents_enriched", documents)
        
        # Update metrics
        metrics.documents_with_llm_enrichment = docs_with_llm
        metrics.documents_baseline_only = len(documents) - docs_with_llm
        metrics.total_entities_extracted = total_entities
        metrics.avg_entities_per_doc = avg_entities
        metrics.end_phase("04_llm_enrichment")
        
        # Save metrics
        metrics_path = output_dir / "04_llm_enrichment_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'batches_processed': total_batches,
            'documents_enriched': enriched_count,
            'new_entities_added': total_new_entities,
            'total_entities': total_entities,
            'llm_calls': metrics.llm_batch_calls,
            'llm_cost': metrics.llm_cost_estimate
        }
        
        state_manager.mark_phase_completed("04_llm_enrichment", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 04 COMPLETE")
        print(f"{'='*80}")
        print(f"Documents enriched: {enriched_count}")
        print(f"New entities: {total_new_entities}")
        print(f"LLM cost: ${metrics.llm_cost_estimate:.2f}")
        print(f"\nNext phase: 05_artifact_creation.py")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"LLM enrichment phase failed: {e}", exc_info=True)
        metrics.end_phase("04_llm_enrichment")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 04: LLM Enrichment (Batched)")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Documents per LLM batch call (default: 10)"
    )
    parser.add_argument(
        "--max-batches",
        type=int,
        help="Maximum batches to process (default: all)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_llm_enrichment(
        output_directory=args.output_directory,
        batch_size=args.batch_size,
        max_batches=args.max_batches,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

