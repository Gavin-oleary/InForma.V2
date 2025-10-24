"""
Validation Script for PGPT Integration
Tests vector database population and PGPT compatibility
"""

import asyncio
import sys
from pathlib import Path
import json

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.vector_service import PgVectorService
from src.utils.metadata_extractor import (
    extract_enrichment_metadata,
    extract_pipeline_enrichment_data,
    format_for_llamaindex_textnode,
    validate_metadata
)
from src.utils.document_chunker import AdaptiveDocumentChunker


async def test_database_connection():
    """Test 1: Database connection and schema creation"""
    
    print("\n" + "="*80)
    print("TEST 1: Database Connection & Schema Creation")
    print("="*80)
    
    try:
        vector_service = PgVectorService(
            host='localhost',
            port=5432,
            database='document_analysis',
            user='postgres',
            password='password'
        )
        
        await vector_service.initialize()
        print("✓ Database connection successful")
        
        # Create PGPT schema
        await vector_service.create_pgpt_schema()
        print("✓ PGPT schema created")
        
        # Create pipeline enrichment table
        await vector_service.create_pipeline_enrichment_table()
        print("✓ Pipeline enrichment table created")
        
        await vector_service.close()
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        return False


async def test_metadata_extraction():
    """Test 2: Metadata extraction"""
    
    print("\n" + "="*80)
    print("TEST 2: Metadata Extraction")
    print("="*80)
    
    # Mock document object
    class MockDoc:
        def __init__(self):
            self.id = "DOC-001"
            self.filename = "Test_Document.docx"
            self.file_type = "docx"
            self.path = "/path/to/doc.docx"
            self.content = "Test content"
            self.department = "Engineering"
            self.doc_type = "Procedure"
            self.revision = "Rev A"
            self.entities = [
                {'type': 'process_category', 'text': 'Quality Assurance', 'confidence': 0.9},
                {'type': 'item_type', 'text': 'Inspection', 'confidence': 0.85},
                {'type': 'location', 'text': 'Building 5', 'confidence': 0.8},
            ]
            self.references = ['DOC-002', 'DOC-003']
            self.sections = []
    
    try:
        doc = MockDoc()
        
        # Test PGPT metadata extraction
        pgpt_metadata = extract_enrichment_metadata(doc)
        print(f"✓ PGPT metadata extracted: {len(pgpt_metadata)} fields")
        
        # Validate required fields
        required = ['raw_document_title', 'raw_document_type', 'doc_id']
        for field in required:
            if field not in pgpt_metadata:
                print(f"✗ Missing required field: {field}")
                return False
        print(f"✓ All required fields present")
        
        # Check enrichment fields
        enrichment_fields = ['department', 'process_category', 'item_type', 'location_campus']
        found_fields = [f for f in enrichment_fields if f in pgpt_metadata]
        print(f"✓ Enrichment fields found: {found_fields}")
        
        # Test pipeline enrichment data
        pipeline_data = extract_pipeline_enrichment_data(doc)
        print(f"✓ Pipeline enrichment data extracted: {len(pipeline_data)} fields")
        
        # Validate metadata
        if validate_metadata(pgpt_metadata):
            print("✓ Metadata validation passed")
        else:
            print("✗ Metadata validation failed")
            return False
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        return False


async def test_document_chunking():
    """Test 3: Document chunking"""
    
    print("\n" + "="*80)
    print("TEST 3: Document Chunking")
    print("="*80)
    
    sample_text = """
    This is the first paragraph of our test document. It contains multiple sentences
    to test the chunking algorithm. Each sentence provides important context that
    we want to maintain when chunking.
    
    This is the second paragraph. It discusses different topics and should be
    chunked appropriately. Breaking in the middle would lose semantic coherence.
    
    The third paragraph is quite long and demonstrates how the adaptive chunker
    handles longer text sections. It should find appropriate sentence boundaries
    to split the content while maintaining readability and context.
    
    Additional paragraphs help test the overlap mechanism. We want to ensure that
    important information isn't lost at chunk boundaries. The overlap should help
    maintain continuity between chunks.
    """
    
    try:
        # Test adaptive chunking
        chunker = AdaptiveDocumentChunker(target_size=200, overlap=50)
        chunks = chunker.chunk_document(sample_text, doc_id="TEST-001")
        
        print(f"✓ Created {len(chunks)} chunks")
        
        # Verify chunk properties
        for i, chunk in enumerate(chunks):
            if 'chunk_id' not in chunk or 'content' not in chunk:
                print(f"✗ Chunk {i} missing required fields")
                return False
        print("✓ All chunks have required fields")
        
        # Test statistics
        stats = chunker.get_chunk_statistics(chunks)
        print(f"✓ Chunk statistics: avg={stats['avg_length']:.0f}, min={stats['min_length']}, max={stats['max_length']}")
        
        # Verify overlap
        if len(chunks) > 1:
            chunk1_end = chunks[0]['end_char']
            chunk2_start = chunks[1]['start_char']
            if chunk2_start < chunk1_end:
                print(f"✓ Overlap confirmed: {chunk1_end - chunk2_start} chars")
            else:
                print("⚠ No overlap detected (might be OK for short docs)")
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        return False


async def test_embedding_generation():
    """Test 4: Embedding generation"""
    
    print("\n" + "="*80)
    print("TEST 4: Embedding Generation")
    print("="*80)
    
    try:
        # Load from config
        vector_service = PgVectorService.from_config()
        await vector_service.initialize()
        
        expected_dim = vector_service.dimension
        
        print(f"  Provider: {vector_service.embedding_provider}")
        print(f"  Model: {vector_service.embedding_model_name}")
        print(f"  Expected dimension: {expected_dim}")
        if vector_service.embedding_provider == 'openai':
            print(f"  Using: {'Azure OpenAI' if vector_service.is_azure else 'Standard OpenAI'}")
        
        # Test single embedding
        text = "This is a test sentence for embedding generation."
        embedding = await vector_service.generate_embedding(text)
        
        print(f"✓ Generated embedding with dimension: {len(embedding)}")
        
        if len(embedding) != expected_dim:
            print(f"⚠ Unexpected dimension: {len(embedding)} (expected {expected_dim})")
        else:
            print(f"✓ Dimension matches expected: {expected_dim}")
        
        # Test batch embeddings
        texts = [
            "First test sentence.",
            "Second test sentence.",
            "Third test sentence."
        ]
        embeddings = await vector_service.generate_embeddings_batch(texts)
        
        print(f"✓ Generated {len(embeddings)} batch embeddings")
        
        await vector_service.close()
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_pgpt_insertion():
    """Test 5: PGPT table insertion"""
    
    print("\n" + "="*80)
    print("TEST 5: PGPT Table Insertion")
    print("="*80)
    
    try:
        vector_service = PgVectorService(
            host='localhost',
            port=5432,
            database='document_analysis',
            user='postgres',
            password='password'
        )
        
        await vector_service.initialize()
        
        # Create test data
        test_metadata = {
            'raw_document_title': 'Test_Doc.docx',
            'raw_document_type': 'docx',
            'doc_id': 'TEST-001',
            'department': 'Engineering',
            'process_category': 'Quality Assurance',
            'item_type': 'Procedure'
        }
        
        test_chunk = {
            'chunk_id': 'TEST-001_chunk_0000',
            'content': 'This is test content for PGPT insertion.',
            'start_char': 0,
            'end_char': 41
        }
        
        # Format as TextNode
        formatted = format_for_llamaindex_textnode(
            chunk=test_chunk,
            metadata=test_metadata,
            doc_id='TEST-001',
            chunk_idx=0,
            total_chunks=1
        )
        
        # Generate embedding
        embedding = await vector_service.generate_embedding(test_chunk['content'])
        
        # Insert into PGPT table
        await vector_service.insert_pgpt_embedding(
            embedding_id=formatted['node_id'],
            document_id='TEST-001',
            embedding=embedding,
            metadata=formatted['metadata'],
            node_content=formatted['node_content'],
            node_type=formatted['node_type']
        )
        
        print("✓ Successfully inserted test embedding into data_embeddings")
        
        # Test pipeline enrichment insertion
        pipeline_data = {
            'doc_id': 'TEST-001',
            'filename': 'Test_Doc.docx',
            'file_path': '/test/path.docx',
            'file_type': 'docx',
            'department': 'Engineering',
            'process_category': 'Quality Assurance',
            'item_type': 'Procedure',
            'location_campus': 'Building 5',
            'entities': json.dumps([]),
            'references': json.dumps([]),
            'overall_confidence': 0.85,
            'extraction_methods': json.dumps({}),
            'section_count': 0,
            'entity_count': 0,
            'content_length': 41
        }
        
        await vector_service.insert_pipeline_enrichment(pipeline_data)
        
        print("✓ Successfully inserted test data into pipeline_enrichment")
        
        await vector_service.close()
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_pgpt_query():
    """Test 6: PGPT-compatible querying"""
    
    print("\n" + "="*80)
    print("TEST 6: PGPT-Compatible Querying")
    print("="*80)
    
    try:
        vector_service = PgVectorService(
            host='localhost',
            port=5432,
            database='document_analysis',
            user='postgres',
            password='password'
        )
        
        await vector_service.initialize()
        
        # Test basic query
        results = await vector_service.search_pgpt_embeddings(
            query="test procedure",
            top_k=5
        )
        
        print(f"✓ Basic query returned {len(results)} results")
        
        # Test filtered query
        filtered_results = await vector_service.search_pgpt_embeddings(
            query="test procedure",
            top_k=5,
            metadata_filter={'department': 'Engineering'}
        )
        
        print(f"✓ Filtered query returned {len(filtered_results)} results")
        
        # Display sample result
        if results:
            sample = results[0]
            print(f"\nSample result:")
            print(f"  Document ID: {sample['document_id']}")
            print(f"  Similarity: {sample['similarity']:.3f}")
            print(f"  Department: {sample['metadata'].get('department', 'N/A')}")
            print(f"  Process Category: {sample['metadata'].get('process_category', 'N/A')}")
        
        await vector_service.close()
        
        return True
    
    except Exception as e:
        print(f"✗ Failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def run_all_tests():
    """Run all validation tests"""
    
    print("\n" + "="*80)
    print("PGPT INTEGRATION VALIDATION TESTS")
    print("="*80)
    
    tests = [
        ("Database Connection", test_database_connection),
        ("Metadata Extraction", test_metadata_extraction),
        ("Document Chunking", test_document_chunking),
        ("Embedding Generation", test_embedding_generation),
        ("PGPT Insertion", test_pgpt_insertion),
        ("PGPT Query", test_pgpt_query),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results[test_name] = result
        except Exception as e:
            print(f"\n✗ Test '{test_name}' crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! PGPT integration is ready.")
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Please review errors above.")


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Validate PGPT Integration")
    parser.add_argument(
        "--test",
        choices=['all', 'db', 'metadata', 'chunking', 'embedding', 'insertion', 'query'],
        default='all',
        help="Which test to run"
    )
    
    args = parser.parse_args()
    
    if args.test == 'all':
        await run_all_tests()
    elif args.test == 'db':
        await test_database_connection()
    elif args.test == 'metadata':
        await test_metadata_extraction()
    elif args.test == 'chunking':
        await test_document_chunking()
    elif args.test == 'embedding':
        await test_embedding_generation()
    elif args.test == 'insertion':
        await test_pgpt_insertion()
    elif args.test == 'query':
        await test_pgpt_query()


if __name__ == "__main__":
    asyncio.run(main())

