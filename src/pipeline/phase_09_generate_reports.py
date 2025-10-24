"""
Phase 09: Generate Reports
- Create comprehensive analysis summary
- Generate document inventory
- Create entity analysis report
- Generate relationship report
- Create executive summary
- Generate detailed markdown report

Final phase that produces human-readable reports.
"""

import asyncio
import logging
from pathlib import Path
import sys
import json
from datetime import datetime
from collections import defaultdict

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_executive_summary(state_manager, documents, schema=None, conflicts=None) -> str:
    """Generate executive summary report"""
    
    state = state_manager.state
    
    # Calculate statistics
    total_docs = len(documents)
    total_entities = sum(len(doc.entities) for doc in documents.values())
    avg_entities = total_entities / total_docs if total_docs > 0 else 0
    
    # Document types
    doc_types = defaultdict(int)
    for doc in documents.values():
        doc_types[doc.file_type] += 1
    
    # Departments
    departments = defaultdict(int)
    for doc in documents.values():
        if doc.department:
            departments[doc.department] += 1
    
    # Entity sources
    entity_sources = defaultdict(int)
    for doc in documents.values():
        for entity in doc.entities:
            source = entity.get('source', 'unknown')
            entity_sources[source] += 1
    
    # Get phase data
    schema_data = state_manager.get_phase_data("01_schema_discovery") or {}
    baseline_data = state_manager.get_phase_data("03_baseline_extraction") or {}
    enrichment_data = state_manager.get_phase_data("04_llm_enrichment") or {}
    conflict_data = state_manager.get_phase_data("07_conflict_detection") or {}
    
    report = f"""# Document Analysis Executive Summary

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Source Directory:** `{state.source_directory}`

## Overview

This report summarizes the automated analysis of {total_docs:,} documents from your corpus.

### Key Statistics

| Metric | Value |
|--------|-------|
| **Total Documents** | {total_docs:,} |
| **Total Entities Extracted** | {total_entities:,} |
| **Average Entities per Document** | {avg_entities:.1f} |
| **Unique Departments** | {len(departments)} |
| **Document Types** | {len(doc_types)} |
| **Conflicts Detected** | {conflict_data.get('total_conflicts', 0)} |

## Document Corpus Composition

### By File Type

| Type | Count | Percentage |
|------|-------|------------|
"""
    
    for dtype, count in sorted(doc_types.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_docs * 100) if total_docs > 0 else 0
        report += f"| {dtype} | {count} | {pct:.1f}% |\n"
    
    if departments:
        report += "\n### By Department\n\n| Department | Documents |\n|------------|----------|\n"
        for dept, count in sorted(departments.items(), key=lambda x: x[1], reverse=True)[:10]:
            report += f"| {dept} | {count} |\n"
    
    report += f"""

## Schema Discovery

The system automatically discovered the following taxonomy from your corpus:

| Category | Items Discovered |
|----------|------------------|
| **Departments** | {schema_data.get('departments_discovered', 0)} |
| **Document Types** | {schema_data.get('document_types_discovered', 0)} |
| **Entity Types** | {schema_data.get('entity_types_discovered', 0)} |
| **Relationship Patterns** | {schema_data.get('relationship_patterns', 0)} |

**Discovery Confidence:** {schema_data.get('confidence', 0):.2f}

## Entity Extraction Performance

### Extraction Pipeline

This analysis used a **phased extraction approach** for optimal cost/quality balance:

1. **Baseline Extraction** (Fast, Free)
   - Filename metadata extraction
   - Keyword matching against taxonomy
   - Pattern-based extraction
   - **Result:** {baseline_data.get('total_entities', 0):,} entities extracted

2. **LLM Enrichment** (Batched, Targeted)
   - Documents processed: {enrichment_data.get('documents_enriched', 0)}
   - New entities added: {enrichment_data.get('new_entities_added', 0):,}
   - LLM calls made: {enrichment_data.get('llm_calls', 0)}
   - Cost: ${enrichment_data.get('llm_cost', 0):.2f}

### Extraction Methods

| Method | Entities | Percentage |
|--------|----------|------------|
"""
    
    for source, count in sorted(entity_sources.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_entities * 100) if total_entities > 0 else 0
        report += f"| {source} | {count:,} | {pct:.1f}% |\n"
    
    # Conflicts section
    if conflict_data:
        report += f"""

## Conflict Analysis

The system detected **{conflict_data.get('total_conflicts', 0)} potential conflicts** across your document corpus.

### By Severity

| Severity | Count |
|----------|-------|
"""
        by_severity = conflict_data.get('by_severity', {})
        for severity in ['high', 'medium', 'low']:
            count = by_severity.get(severity, 0)
            report += f"| {severity.capitalize()} | {count} |\n"
        
        report += "\n### By Type\n\n| Type | Count |\n|------|-------|\n"
        by_type = conflict_data.get('by_type', {})
        for ctype, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
            report += f"| {ctype} | {count} |\n"
    
    # Artifacts section
    artifact_data = state_manager.get_phase_data("05_artifact_creation") or {}
    if artifact_data.get('artifacts_created'):
        report += f"""

## Corpus Knowledge Artifacts

The following artifacts were generated to improve retrieval and understanding:

"""
        for artifact in artifact_data.get('artifact_list', []):
            report += f"- ✓ {artifact}\n"
    
    # Pipeline performance
    report += f"""

## Pipeline Performance

### Phases Completed

"""
    
    for phase in state.phases_completed:
        report += f"- ✓ {phase}\n"
    
    processing_time = "N/A"
    if state.started_at and state.last_updated:
        start = datetime.fromisoformat(state.started_at)
        end = datetime.fromisoformat(state.last_updated)
        duration = end - start
        minutes = duration.total_seconds() / 60
        processing_time = f"{minutes:.1f} minutes"
    
    report += f"""

### Performance Metrics

- **Total Processing Time:** {processing_time}
- **Documents Processed:** {state.documents_processed}/{state.total_documents}
- **Documents Failed:** {state.documents_failed}
- **Success Rate:** {(state.documents_processed/state.total_documents*100) if state.total_documents > 0 else 0:.1f}%

## Recommendations

Based on the analysis results:

"""
    
    # Generate recommendations
    recommendations = []
    
    # Coverage recommendations
    coverage = baseline_data.get('docs_with_entities', 0) / total_docs if total_docs > 0 else 0
    if coverage < 0.90:
        recommendations.append(f"📊 **Improve Coverage:** Only {coverage*100:.1f}% of documents have entities. Consider expanding taxonomy or rerunning LLM enrichment.")
    
    # Conflict recommendations
    high_conflicts = conflict_data.get('by_severity', {}).get('high', 0)
    if high_conflicts > 0:
        recommendations.append(f"⚠️ **Address Critical Conflicts:** {high_conflicts} high-severity conflicts detected. Review conflict report for details.")
    
    # LLM enrichment recommendation
    llm_enriched = enrichment_data.get('documents_enriched', 0)
    if llm_enriched < total_docs * 0.5:
        recommendations.append(f"🤖 **Consider More LLM Enrichment:** Only {llm_enriched}/{total_docs} documents received LLM enrichment. Run phase 04 with larger --max-batches for better coverage.")
    
    # Quality recommendations
    artifact_data = state_manager.get_phase_data("05_artifact_creation") or {}
    if 'quality_report' in artifact_data.get('artifact_list', []):
        recommendations.append("📋 **Review Quality Report:** Check `artifacts/quality_report.json` for specific improvement recommendations.")
    
    if not recommendations:
        recommendations.append("✅ **Analysis Complete:** Corpus is well-analyzed. Proceed to knowledge graph visualization and querying.")
    
    for rec in recommendations:
        report += f"\n{rec}\n"
    
    report += """

## Next Steps

1. **Review Artifacts:** Explore generated artifacts in `artifacts/` directory
2. **Address Conflicts:** Review and resolve conflicts in `conflict_report.md`
3. **Load Knowledge Graph:** Import into Neo4j using `import_to_neo4j.sh`
4. **Use Master Index:** Leverage master index for fast retrieval
5. **Apply Enrichment Guide:** Follow recommendations in enrichment guide

## Generated Outputs

All analysis outputs can be found in the output directory:

- `discovered_schema.json` - Automatically discovered taxonomy
- `clarification_questions.json` - Interactive clarification questions
- `conflict_report.md` - Detailed conflict analysis
- `knowledge_graph.cypher` - Neo4j import script
- `artifacts/` - Corpus knowledge artifacts
  - `master_index.json` - Fast lookup index
  - `ontology.json` - Hierarchical ontology
  - `glossary.json` - Domain glossary
  - `quality_report.json` - Data quality assessment
  - `enrichment_guide.json` - Improvement priorities

---

*This analysis was performed using an automated, LLM-driven pipeline with intelligent batching for cost optimization.*
"""
    
    return report


def generate_detailed_inventory(documents, output_dir: Path):
    """Generate detailed document inventory"""
    
    inventory = []
    
    for doc_id, doc in documents.items():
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
            'references': len(doc.references),
            'content_length': len(doc.content)
        })
    
    # Save as JSON
    json_path = output_dir / "document_inventory.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            'total_documents': len(inventory),
            'generated_at': datetime.now().isoformat(),
            'documents': inventory
        }, f, indent=2, ensure_ascii=False)
    
    # Save as CSV
    csv_path = output_dir / "document_inventory.csv"
    import csv
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        if inventory:
            writer = csv.DictWriter(f, fieldnames=inventory[0].keys())
            writer.writeheader()
            writer.writerows(inventory)
    
    return json_path, csv_path


def generate_entity_report(documents, output_dir: Path):
    """Generate entity analysis report"""
    
    # Aggregate entity statistics
    entity_by_type = defaultdict(lambda: defaultdict(int))
    entity_documents = defaultdict(set)
    
    for doc_id, doc in documents.items():
        for entity in doc.entities:
            etype = entity.get('type', 'unknown')
            etext = entity.get('text', '').lower()
            
            entity_by_type[etype][etext] += 1
            entity_documents[etext].add(doc_id)
    
    # Build report
    report = {
        'generated_at': datetime.now().isoformat(),
        'total_unique_entities': sum(len(entities) for entities in entity_by_type.values()),
        'by_type': {}
    }
    
    for etype, entities in entity_by_type.items():
        top_entities = sorted(
            entities.items(),
            key=lambda x: x[1],
            reverse=True
        )[:50]  # Top 50 per type
        
        report['by_type'][etype] = {
            'total_unique': len(entities),
            'total_mentions': sum(entities.values()),
            'top_entities': [
                {
                    'text': text,
                    'mentions': count,
                    'documents': len(entity_documents[text])
                }
                for text, count in top_entities
            ]
        }
    
    json_path = output_dir / "entity_report.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    return json_path


async def run_generate_reports(
    output_directory: str,
    force_rerun: bool = False
):
    """
    Run report generation phase
    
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
    required_phases = ["00_preprocessing"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("09_generate_reports") and not force_rerun:
        logger.info("Report generation phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("09_generate_reports")
    
    print(f"\n{'='*80}")
    print("PHASE 09: GENERATE REPORTS")
    print(f"{'='*80}\n")
    
    state_manager.mark_phase_started("09_generate_reports")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        
        # Try enriched documents first, fall back to baseline, then original
        documents = state_manager.load_checkpoint("documents_enriched")
        if documents is None:
            documents = state_manager.load_checkpoint("documents_with_baseline")
        if documents is None:
            documents = state_manager.load_checkpoint("documents")
        
        if documents is None:
            raise RuntimeError("Documents checkpoint not found")
        
        schema = state_manager.load_checkpoint("schema")
        conflicts = state_manager.load_checkpoint("conflicts")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Generate reports
        reports_dir = output_dir / "reports"
        reports_dir.mkdir(exist_ok=True)
        
        reports_generated = []
        
        # 1. Executive Summary
        print("\nGenerating executive summary...")
        exec_summary = generate_executive_summary(state_manager, documents, schema, conflicts)
        exec_path = reports_dir / "EXECUTIVE_SUMMARY.md"
        with open(exec_path, 'w', encoding='utf-8') as f:
            f.write(exec_summary)
        reports_generated.append(str(exec_path))
        print(f"  ✓ {exec_path}")
        
        # 2. Document Inventory
        print("\nGenerating document inventory...")
        json_path, csv_path = generate_detailed_inventory(documents, reports_dir)
        reports_generated.extend([str(json_path), str(csv_path)])
        print(f"  ✓ {json_path}")
        print(f"  ✓ {csv_path}")
        
        # 3. Entity Report
        print("\nGenerating entity analysis report...")
        entity_path = generate_entity_report(documents, reports_dir)
        reports_generated.append(str(entity_path))
        print(f"  ✓ {entity_path}")
        
        # 4. Copy key files to reports directory for convenience
        print("\nCopying key analysis files...")
        key_files = [
            'discovered_schema.json',
            'conflict_report.md',
            'clarification_questions.json'
        ]
        
        for filename in key_files:
            src = output_dir / filename
            if src.exists():
                import shutil
                dst = reports_dir / filename
                shutil.copy2(src, dst)
                print(f"  ✓ Copied {filename}")
        
        # Update metrics
        metrics.end_phase("09_generate_reports")
        
        # Save metrics
        metrics_path = output_dir / "09_generate_reports_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'reports_generated': len(reports_generated),
            'reports_dir': str(reports_dir),
            'report_files': reports_generated
        }
        
        state_manager.mark_phase_completed("09_generate_reports", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 09 COMPLETE")
        print(f"{'='*80}")
        print(f"Reports generated: {len(reports_generated)}")
        print(f"Reports directory: {reports_dir}")
        print(f"\nKey reports:")
        print(f"  📊 Executive Summary: {reports_dir / 'EXECUTIVE_SUMMARY.md'}")
        print(f"  📋 Document Inventory: {reports_dir / 'document_inventory.csv'}")
        print(f"  🏷️  Entity Report: {reports_dir / 'entity_report.json'}")
        print(f"\n{'='*80}")
        print("🎉 ALL PIPELINE PHASES COMPLETE!")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Report generation phase failed: {e}", exc_info=True)
        metrics.end_phase("09_generate_reports")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 09: Generate Reports")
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
    
    await run_generate_reports(
        output_directory=args.output_directory,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

