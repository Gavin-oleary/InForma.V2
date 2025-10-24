"""
Phase 07: Conflict Detection
- Rule-based conflict detection (fast, deterministic)
- Pattern-based conflict detection (contradictory requirements)
- LLM-based conflict detection (semantic conflicts, batched)
- Generate conflict report with resolution suggestions

Uses comprehensive multi-strategy approach.
"""

import asyncio
import logging
from pathlib import Path
import sys
import json

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.core.conflict_detector import ConflictDetectionService
from src.core.document_processor import DistributedDocumentAnalyzer
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_conflict_detection(
    output_directory: str,
    use_llm: bool = True,
    force_rerun: bool = False
):
    """
    Run conflict detection phase
    
    Args:
        output_directory: Path to output directory
        use_llm: If True, run LLM-based conflict detection (costs API calls)
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing", "03_baseline_extraction"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("09_conflict_detection") and not force_rerun:
        logger.info("Conflict detection phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("09_conflict_detection")
    
    print(f"\n{'='*80}")
    print("PHASE 09: CONFLICT DETECTION")
    print(f"{'='*80}")
    print(f"LLM-based detection: {'Enabled' if use_llm else 'Disabled'}")
    print()
    
    state_manager.mark_phase_started("09_conflict_detection")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        
        # Try enriched documents first, fall back to baseline
        documents = state_manager.load_checkpoint("documents_enriched")
        if documents is None:
            documents = state_manager.load_checkpoint("documents_with_baseline")
        
        if documents is None:
            raise RuntimeError("Documents checkpoint not found")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Create analyzer instance
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        
        # Initialize conflict detection service
        llm_caller = analyzer if use_llm else None
        conflict_service = ConflictDetectionService(
            analyzer=analyzer,
            llm_caller=llm_caller
        )
        
        # Run conflict detection
        conflicts = await conflict_service.detect_all_conflicts(metrics=metrics)
        
        # Generate conflict report
        conflict_report = conflict_service.generate_conflict_report()
        
        # Save conflict report
        report_path = output_dir / "conflict_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(conflict_report, f, indent=2, ensure_ascii=False)
        
        # Generate human-readable report
        markdown_report = generate_markdown_conflict_report(conflict_report)
        markdown_path = output_dir / "conflict_report.md"
        with open(markdown_path, 'w', encoding='utf-8') as f:
            f.write(markdown_report)
        
        # Update metrics
        metrics.conflicts_detected = len(conflicts)
        metrics.end_phase("09_conflict_detection")
        
        # Save metrics
        metrics_path = output_dir / "09_conflict_detection_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Save checkpoint
        state_manager.save_checkpoint("conflicts", conflicts)
        state_manager.save_checkpoint("conflict_service", conflict_service)
        
        # Mark phase complete
        phase_data = {
            'total_conflicts': len(conflicts),
            'by_severity': conflict_report['by_severity'],
            'by_type': conflict_report['by_type'],
            'by_detection_method': conflict_report.get('by_detection_method', {}),
            'report_path': str(report_path)
        }
        
        state_manager.mark_phase_completed("09_conflict_detection", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 09 COMPLETE")
        print(f"{'='*80}")
        print(f"Conflicts detected: {len(conflicts)}")
        print(f"  High severity: {conflict_report['by_severity'].get('high', 0)}")
        print(f"  Medium severity: {conflict_report['by_severity'].get('medium', 0)}")
        print(f"  Low severity: {conflict_report['by_severity'].get('low', 0)}")
        print(f"\nReports saved to:")
        print(f"  JSON: {report_path}")
        print(f"  Markdown: {markdown_path}")
        print(f"\n{'='*80}")
        print("🎉 ALL PIPELINE PHASES COMPLETE!")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Conflict detection phase failed: {e}", exc_info=True)
        metrics.end_phase("09_conflict_detection")
        raise


def generate_markdown_conflict_report(conflict_report: dict) -> str:
    """Generate human-readable markdown conflict report"""
    
    md = f"""# Conflict Detection Report

## Summary

- **Total Conflicts:** {conflict_report['total_conflicts']}

### By Severity

| Severity | Count |
|----------|-------|
"""
    
    for severity in ['high', 'medium', 'low']:
        count = conflict_report['by_severity'].get(severity, 0)
        md += f"| {severity.capitalize()} | {count} |\n"
    
    md += "\n### By Type\n\n| Type | Count |\n|------|-------|\n"
    
    for ctype, count in sorted(conflict_report['by_type'].items(), key=lambda x: x[1], reverse=True):
        md += f"| {ctype} | {count} |\n"
    
    if 'by_detection_method' in conflict_report:
        md += "\n### By Detection Method\n\n| Method | Count |\n|--------|-------|\n"
        for method, count in conflict_report['by_detection_method'].items():
            md += f"| {method} | {count} |\n"
    
    md += "\n## Conflicts\n\n"
    
    # Group by severity
    for severity in ['high', 'medium', 'low']:
        severity_conflicts = [
            c for c in conflict_report['conflicts']
            if c['severity'] == severity
        ]
        
        if severity_conflicts:
            md += f"\n### {severity.capitalize()} Severity ({len(severity_conflicts)})\n\n"
            
            for i, conflict in enumerate(severity_conflicts, 1):
                md += f"#### {i}. {conflict['type']}\n\n"
                md += f"**Documents:** {conflict['doc1']} ↔ {conflict['doc2']}\n\n"
                md += f"**Description:** {conflict['description']}\n\n"
                
                if conflict.get('evidence'):
                    md += "**Evidence:**\n\n"
                    for evidence in conflict['evidence'][:3]:
                        md += f"- {evidence}\n"
                    md += "\n"
                
                if conflict.get('suggested_resolution'):
                    md += f"**Suggested Resolution:** {conflict['suggested_resolution']}\n\n"
                
                md += f"**Confidence:** {conflict.get('confidence', 0):.2f}\n\n"
                md += f"**Detected by:** {conflict.get('detected_by', 'unknown')}\n\n"
                md += "---\n\n"
    
    return md


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 07: Conflict Detection")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Disable LLM-based conflict detection (faster, no API costs)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_conflict_detection(
        output_directory=args.output_directory,
        use_llm=not args.no_llm,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

