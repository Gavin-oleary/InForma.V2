"""
Quick script to check VDB metadata population
"""
import asyncio
import asyncpg
import os
from pathlib import Path

async def check_metadata():
    # Connect to database
    conn = await asyncpg.connect(
        host=os.getenv('PGVECTOR_HOST', 'localhost'),
        port=int(os.getenv('PGVECTOR_PORT', '5432')),
        database=os.getenv('PGVECTOR_DATABASE', 'document_analysis'),
        user=os.getenv('PGVECTOR_USER', 'postgres'),
        password=os.getenv('PGVECTOR_PASSWORD', 'admin')
    )
    
    try:
        # Check pipeline_enrichment table
        print("\n" + "="*80)
        print("PIPELINE_ENRICHMENT TABLE - Metadata Sample")
        print("="*80)
        
        rows = await conn.fetch("""
            SELECT 
                filename,
                department,
                process_category,
                item_type,
                location_campus,
                status,
                revision,
                priority
            FROM private_gpt.pipeline_enrichment
            WHERE department IS NOT NULL
            LIMIT 10
        """)
        
        if rows:
            for row in rows:
                print(f"\n{row['filename']}")
                print(f"  Department: {row['department']}")
                print(f"  Process Category: {row['process_category']}")
                print(f"  Item Type: {row['item_type']}")
                print(f"  Location: {row['location_campus']}")
                print(f"  Status: {row['status']}")
                print(f"  Revision: {row['revision']}")
                print(f"  Priority: {row['priority']}")
        else:
            print("No rows with department populated!")
        
        # Statistics
        print("\n" + "="*80)
        print("METADATA COVERAGE STATISTICS")
        print("="*80)
        
        stats = await conn.fetchrow("""
            SELECT 
                COUNT(*) as total,
                COUNT(department) as with_dept,
                COUNT(process_category) as with_proc_cat,
                COUNT(item_type) as with_item_type,
                COUNT(location_campus) as with_location,
                COUNT(status) as with_status,
                COUNT(revision) as with_revision,
                COUNT(priority) as with_priority
            FROM private_gpt.pipeline_enrichment
        """)
        
        total = stats['total']
        print(f"\nTotal Documents: {total}")
        print(f"Department: {stats['with_dept']} ({stats['with_dept']/total*100:.1f}%)")
        print(f"Process Category: {stats['with_proc_cat']} ({stats['with_proc_cat']/total*100:.1f}%)")
        print(f"Item Type: {stats['with_item_type']} ({stats['with_item_type']/total*100:.1f}%)")
        print(f"Location: {stats['with_location']} ({stats['with_location']/total*100:.1f}%)")
        print(f"Status: {stats['with_status']} ({stats['with_status']/total*100:.1f}%)")
        print(f"Revision: {stats['with_revision']} ({stats['with_revision']/total*100:.1f}%)")
        print(f"Priority: {stats['with_priority']} ({stats['with_priority']/total*100:.1f}%)")
        
        # Check data_embeddings metadata
        print("\n" + "="*80)
        print("DATA_EMBEDDINGS TABLE - Metadata Sample")
        print("="*80)
        
        embed_rows = await conn.fetch("""
            SELECT 
                metadata_
            FROM private_gpt.data_embeddings
            LIMIT 5
        """)
        
        if embed_rows:
            import json
            for i, row in enumerate(embed_rows, 1):
                metadata = json.loads(row['metadata_'])
                print(f"\nChunk {i}:")
                print(f"  Department: {metadata.get('department', 'N/A')}")
                print(f"  Process Category: {metadata.get('process_category', 'N/A')}")
                print(f"  Item Type: {metadata.get('item_type', 'N/A')}")
                print(f"  Doc ID: {metadata.get('doc_id', 'N/A')}")
        
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(check_metadata())

