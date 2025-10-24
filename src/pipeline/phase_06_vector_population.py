"""
Phase 06: Vector Database Population
- Extract enrichment metadata for PGPT compatibility
- Chunk documents with sentence boundary awareness
- Generate embeddings
- Populate data_embeddings (PGPT) and pipeline_enrichment tables
- Enable filtered RAG retrieval
"""

import asyncio
import logging
from pathlib import Path
import sys
import json
import os
import yaml
import hashlib

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.metrics_tracker import AnalysisMetrics
from src.utils.metadata_extractor import (
    extract_enrichment_metadata,
    extract_pipeline_enrichment_data,
    format_for_llamaindex_textnode
)
from src.utils.document_chunker import AdaptiveDocumentChunker
from src.services.vector_service import PgVectorService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_document_hash(content: str) -> str:
    """Create SHA256 hash of document content"""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


async def run_vector_population(
    output_directory: str,
    batch_size: int = 50,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    force_rerun: bool = False
):
    """
    Populate vector database with enrichment metadata
    
    Args:
        output_directory: Output directory
        batch_size: Documents per processing batch
        chunk_size: Characters per chunk (default: 1000)
        chunk_overlap: Overlap between chunks (default: 200)
        force_rerun: Force rerun even if completed
    """
    
    output_dir = Path(output_directory)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("06_vector_population") and not force_rerun:
        logger.info("Vector population phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("06_vector_population")
    
    print(f"\n{'='*80}")
    print("PHASE 06: VECTOR DATABASE POPULATION")
    print(f"{'='*80}")
    print(f"Chunk size: {chunk_size} chars")
    print(f"Chunk overlap: {chunk_overlap} chars")
    print(f"Batch size: {batch_size} documents")
    print()
    
    state_manager.mark_phase_started("06_vector_population")
    
    try:
        # Load enriched documents
        print("Loading documents...")
        
        # Try to load from various checkpoints
        documents = None
        checkpoints_to_try = [
            "documents_enriched",       # Phase 04
            "documents_with_baseline",  # Phase 03
            "processed_documents"       # Phase 00
        ]
        
        for checkpoint in checkpoints_to_try:
            documents = state_manager.load_checkpoint(checkpoint)
            if documents:
                logger.info(f"Loaded documents from checkpoint: {checkpoint}")
                break
        
        if documents is None:
            raise RuntimeError("No documents found. Run Phase 00-04 first.")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Initialize services
        print("\nInitializing vector database service...")
        
        # Load vector service from config
        vector_service = PgVectorService.from_config()
        
        print(f"  Database: {vector_service.database} @ {vector_service.host}:{vector_service.port}")
        print(f"  Embedding model: {vector_service.embedding_model_name} (dim: {vector_service.dimension})")
        print(f"  Provider: {'Azure OpenAI' if vector_service.is_azure else vector_service.embedding_provider}")
        
        await vector_service.initialize()
        
        # Create PGPT-compatible tables
        print("  Creating PGPT-compatible schema...")
        await vector_service.create_pgpt_schema()
        
        # Create pipeline enrichment table
        print("  Creating pipeline_enrichment table...")
        await vector_service.create_pipeline_enrichment_table()
        
        print("  ✓ Vector service initialized")
        
        # Initialize chunker
        chunker = AdaptiveDocumentChunker(
            target_size=chunk_size,
            overlap=chunk_overlap
        )
        
        # Process documents
        print(f"\nProcessing {len(documents)} documents...")
        
        processed_count = 0
        total_chunks = 0
        failed_docs = []
        
        doc_list = list(documents.values()) if isinstance(documents, dict) else documents
        
        for i, doc in enumerate(doc_list, 1):
            try:
                # Extract metadata for PGPT
                pgpt_metadata = extract_enrichment_metadata(doc)
                
                # Extract full enrichment data
                pipeline_data = extract_pipeline_enrichment_data(doc)
                
                # Chunk document
                content = getattr(doc, 'content', '')
                if not content:
                    logger.warning(f"No content for {doc.filename}")
                    continue
                
                chunks = chunker.chunk_document(content, doc_id=doc.id)
                
                if not chunks:
                    logger.warning(f"No chunks generated for {doc.filename}")
                    continue
                
                # Insert into data_docstore (document storage)
                doc_hash = create_document_hash(content)
                doc_data = json.dumps({
                    'id': doc.id,
                    'filename': doc.filename,
                    'file_type': getattr(doc, 'file_type', None),
                    'content': content[:5000],  # First 5000 chars for preview
                    'metadata': pgpt_metadata
                })
                await vector_service.insert_docstore(
                    doc_id=doc.id,
                    doc_hash=doc_hash,
                    ref_doc_id=doc.id,
                    metadata=pgpt_metadata,
                    data=doc_data
                )
                logger.debug(f"✓ Inserted {doc.id} into data_docstore")
                
                # Prepare chunks for embedding
                embedding_records = []
                
                for chunk_idx, chunk in enumerate(chunks):
                    # Format as LlamaIndex TextNode
                    formatted = format_for_llamaindex_textnode(
                        chunk=chunk,
                        metadata=pgpt_metadata.copy(),
                        doc_id=doc.id,
                        chunk_idx=chunk_idx,
                        total_chunks=len(chunks)
                    )
                    
                    # Generate embedding for chunk
                    embedding = await vector_service.generate_embedding(chunk['content'])
                    
                    embedding_records.append({
                        'embedding_id': formatted['node_id'],
                        'document_id': doc.id,
                        'embedding': embedding,
                        'metadata': formatted['metadata'],
                        'node_content': formatted['node_content'],
                        'node_type': formatted['node_type']
                    })
                
                # Batch insert into data_embeddings table
                if embedding_records:
                    await vector_service.insert_pgpt_embeddings_batch(embedding_records)
                
                # Insert into data_indexstore (index metadata)
                index_struct = json.dumps({
                    'doc_id': doc.id,
                    'chunk_count': len(chunks),
                    'embedding_count': len(embedding_records),
                    'metadata': pgpt_metadata
                })
                await vector_service.insert_indexstore(
                    index_id=f"index_{doc.id}",
                    index_struct=index_struct
                )
                logger.debug(f"✓ Inserted {doc.id} into data_indexstore")
                
                # Insert into pipeline_enrichment table
                await vector_service.insert_pipeline_enrichment(pipeline_data)
                logger.debug(f"✓ Inserted {doc.id} into pipeline_enrichment")
                
                processed_count += 1
                total_chunks += len(chunks)
                
                if i % 10 == 0:
                    print(f"  Processed {i}/{len(doc_list)} documents ({total_chunks} chunks)...")
            
            except Exception as e:
                logger.error(f"Failed to process {doc.filename}: {e}", exc_info=True)
                failed_docs.append(doc.filename)
                continue
        
        print(f"\n  ✓ Successfully processed {processed_count} documents")
        print(f"  ✓ Generated {total_chunks} chunks")
        
        if failed_docs:
            print(f"  ⚠ Failed to process {len(failed_docs)} documents")
            for failed in failed_docs[:10]:  # Show first 10
                print(f"    - {failed}")
        
        # Get statistics
        print("\nRetrieving vector DB statistics...")
        stats = await vector_service.get_statistics()
        
        print(f"\n{'='*70}")
        print(f"VECTOR DATABASE POPULATION SUMMARY")
        print(f"{'='*70}")
        print(f"\nTable: private_gpt.data_embeddings (Vector Store)")
        print(f"  Rows: {stats['data_embeddings']['count']:,}")
        print(f"  Size: {stats['data_embeddings']['size']}")
        
        print(f"\nTable: private_gpt.data_docstore (Document Store)")
        print(f"  Rows: {stats['data_docstore']['count']:,}")
        print(f"  Size: {stats['data_docstore']['size']}")
        
        print(f"\nTable: private_gpt.data_indexstore (Index Store)")
        print(f"  Rows: {stats['data_indexstore']['count']:,}")
        print(f"  Size: {stats['data_indexstore']['size']}")
        
        print(f"\nTable: private_gpt.pipeline_enrichment (Enrichment Data)")
        print(f"  Rows: {stats['pipeline_enrichment']['count']:,}")
        print(f"  Size: {stats['pipeline_enrichment']['size']}")
        print(f"{'='*70}")
        
        # Update metrics
        metrics.documents_processed = processed_count
        metrics.end_phase("06_vector_population")
        
        # Save metrics
        metrics_path = output_dir / "06_vector_population_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'documents_processed': processed_count,
            'total_chunks': total_chunks,
            'failed_documents': len(failed_docs),
            'chunk_size': chunk_size,
            'chunk_overlap': chunk_overlap,
            'vector_db_stats': stats
        }
        
        state_manager.mark_phase_completed("06_vector_population", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 06 COMPLETE")
        print(f"{'='*80}")
        print(f"Documents populated: {processed_count}")
        print(f"Chunks created: {total_chunks}")
        print(f"Ready for RAG retrieval in private-gpt!")
        print(f"\nNext phase: 07_conflict_detection.py")
        print(f"{'='*80}\n")
        
        # Cleanup
        await vector_service.close()
    
    except Exception as e:
        logger.error(f"Vector population phase failed: {e}", exc_info=True)
        metrics.end_phase("06_vector_population")
        raise


async def test_pgpt_query(output_directory: str):
    """
    Test querying the PGPT-compatible vector database
    
    Args:
        output_directory: Output directory with state
    """
    
    output_dir = Path(output_directory)
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found.")
    
    # Initialize service from config
    vector_service = PgVectorService.from_config()
    await vector_service.initialize()
    
    # Test queries
    test_queries = [
        {
            'query': 'inspection procedures',
            'filters': {}
        },
        {
            'query': 'safety requirements',
            'filters': {'department': 'Engineering'}
        },
        {
            'query': 'quality assurance',
            'filters': {'process_category': 'Quality Assurance'}
        }
    ]
    
    print("\n" + "="*80)
    print("TESTING PGPT-COMPATIBLE QUERIES")
    print("="*80 + "\n")
    
    for test in test_queries:
        print(f"Query: '{test['query']}'")
        if test['filters']:
            print(f"Filters: {test['filters']}")
        
        results = await vector_service.search_pgpt_embeddings(
            query=test['query'],
            top_k=5,
            metadata_filter=test['filters']
        )
        
        print(f"Results: {len(results)} found\n")
        
        for i, result in enumerate(results[:3], 1):
            print(f"  {i}. Similarity: {result['similarity']:.3f}")
            print(f"     Document: {result['document_id']}")
            metadata = result['metadata']
            print(f"     Department: {metadata.get('department', 'N/A')}")
            print(f"     Process Category: {metadata.get('process_category', 'N/A')}")
            print()
    
    await vector_service.close()


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 06: Vector Database Population")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Documents per processing batch"
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1000,
        help="Characters per chunk (default: 1000)"
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=200,
        help="Overlap between chunks (default: 200)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Test querying the PGPT database"
    )
    
    args = parser.parse_args()
    
    if args.test:
        await test_pgpt_query(args.output_directory)
    else:
        await run_vector_population(
            output_directory=args.output_directory,
            batch_size=args.batch_size,
            chunk_size=args.chunk_size,
            chunk_overlap=args.chunk_overlap,
            force_rerun=args.force
        )


if __name__ == "__main__":
    asyncio.run(main())

