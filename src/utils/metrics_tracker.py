"""
Analysis Metrics Tracking System
Tracks performance, costs, quality, and coverage metrics across the pipeline
"""

from dataclasses import dataclass, field
from typing import Dict, List
from datetime import datetime
import time


@dataclass
class AnalysisMetrics:
    """Comprehensive metrics tracking for document analysis pipeline"""
    
    # Timing metrics
    phase_timings: Dict[str, float] = field(default_factory=dict)
    phase_start_times: Dict[str, float] = field(default_factory=dict)
    total_processing_time: float = 0.0
    pipeline_start_time: float = field(default_factory=time.time)
    
    # LLM usage metrics
    llm_calls_made: int = 0
    llm_tokens_input: int = 0
    llm_tokens_output: int = 0
    llm_cost_estimate: float = 0.0
    llm_failures: int = 0
    llm_timeouts: int = 0
    llm_batch_calls: int = 0
    llm_single_calls: int = 0  # Should be 0 in optimized pipeline
    
    # Document processing metrics
    documents_processed: int = 0
    documents_failed: int = 0
    documents_with_llm_enrichment: int = 0
    documents_baseline_only: int = 0
    
    # Entity extraction metrics
    total_entities_extracted: int = 0
    entities_by_source: Dict[str, int] = field(default_factory=dict)
    avg_entities_per_doc: float = 0.0
    avg_confidence_score: float = 0.0
    
    # Quality metrics
    extraction_coverage: float = 0.0  # % of docs with entities
    high_confidence_ratio: float = 0.0  # % entities with conf > 0.8
    
    # Extraction method breakdown
    extraction_methods_used: Dict[str, int] = field(default_factory=dict)
    fallback_count: int = 0
    
    # Conflict detection metrics
    conflicts_detected: int = 0
    conflicts_by_severity: Dict[str, int] = field(default_factory=dict)
    conflicts_by_type: Dict[str, int] = field(default_factory=dict)
    
    # Relationship metrics
    relationships_discovered: int = 0
    relationships_by_type: Dict[str, int] = field(default_factory=dict)
    
    # Artifact metrics
    artifacts_created: List[str] = field(default_factory=list)
    schema_iterations: int = 0
    taxonomy_terms: int = 0
    
    # Interactive engagement metrics
    clarification_questions_asked: int = 0
    user_responses_received: int = 0
    
    def start_phase(self, phase_name: str):
        """Mark the start of a processing phase"""
        self.phase_start_times[phase_name] = time.time()
        print(f"\n{'='*80}")
        print(f"Starting Phase: {phase_name}")
        print(f"{'='*80}")
    
    def end_phase(self, phase_name: str):
        """Mark the end of a processing phase and calculate duration"""
        if phase_name in self.phase_start_times:
            elapsed = time.time() - self.phase_start_times[phase_name]
            self.phase_timings[phase_name] = elapsed
            print(f"✓ {phase_name} completed in {elapsed:.1f}s ({elapsed/60:.1f} min)")
            del self.phase_start_times[phase_name]
    
    def log_llm_call(self, tokens_in: int = 0, tokens_out: int = 0, 
                     is_batch: bool = False, failed: bool = False, 
                     timeout: bool = False):
        """Log an LLM API call"""
        self.llm_calls_made += 1
        self.llm_tokens_input += tokens_in
        self.llm_tokens_output += tokens_out
        
        if is_batch:
            self.llm_batch_calls += 1
        else:
            self.llm_single_calls += 1
        
        if failed:
            self.llm_failures += 1
        if timeout:
            self.llm_timeouts += 1
        
        # Cost calculation (Claude Sonnet 4 pricing)
        # Input: $3/MTok, Output: $15/MTok
        cost_input = (tokens_in / 1_000_000) * 3.0
        cost_output = (tokens_out / 1_000_000) * 15.0
        self.llm_cost_estimate += (cost_input + cost_output)
    
    def log_entity_extraction(self, source: str, count: int = 1):
        """Log entity extraction by source method"""
        self.total_entities_extracted += count
        self.extraction_methods_used[source] = \
            self.extraction_methods_used.get(source, 0) + count
    
    def log_conflict(self, conflict_type: str, severity: str):
        """Log a detected conflict"""
        self.conflicts_detected += 1
        self.conflicts_by_type[conflict_type] = \
            self.conflicts_by_type.get(conflict_type, 0) + 1
        self.conflicts_by_severity[severity] = \
            self.conflicts_by_severity.get(severity, 0) + 1
    
    def log_relationship(self, rel_type: str):
        """Log a discovered relationship"""
        self.relationships_discovered += 1
        self.relationships_by_type[rel_type] = \
            self.relationships_by_type.get(rel_type, 0) + 1
    
    def log_artifact_created(self, artifact_name: str):
        """Log creation of corpus knowledge artifact"""
        if artifact_name not in self.artifacts_created:
            self.artifacts_created.append(artifact_name)
            print(f"  ✓ Artifact created: {artifact_name}")
    
    def calculate_final_metrics(self, analyzer):
        """Calculate final derived metrics from analyzer state"""
        if self.documents_processed > 0:
            self.avg_entities_per_doc = \
                self.total_entities_extracted / self.documents_processed
            
            docs_with_entities = sum(
                1 for doc in analyzer.documents.values() 
                if len(doc.entities) > 0
            )
            self.extraction_coverage = docs_with_entities / self.documents_processed
            
            # Calculate average confidence
            all_confidences = [
                entity.get('confidence', 0.0)
                for doc in analyzer.documents.values()
                for entity in doc.entities
            ]
            if all_confidences:
                self.avg_confidence_score = sum(all_confidences) / len(all_confidences)
                high_conf_count = sum(1 for c in all_confidences if c > 0.8)
                self.high_confidence_ratio = high_conf_count / len(all_confidences)
        
        self.total_processing_time = time.time() - self.pipeline_start_time
    
    def generate_report(self) -> str:
        """Generate comprehensive metrics report"""
        
        report = f"""
{'='*80}
ANALYSIS METRICS REPORT
{'='*80}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

OVERALL PERFORMANCE
-------------------
Total Processing Time: {self.total_processing_time:.1f}s ({self.total_processing_time/60:.1f} min)
Documents Processed: {self.documents_processed}
Documents Failed: {self.documents_failed}
Success Rate: {(self.documents_processed/(self.documents_processed+self.documents_failed)*100) if (self.documents_processed+self.documents_failed) > 0 else 0:.1f}%

PHASE TIMINGS
-------------
"""
        for phase, duration in sorted(self.phase_timings.items()):
            pct = (duration / self.total_processing_time * 100) if self.total_processing_time > 0 else 0
            report += f"  {phase:.<50} {duration:>8.1f}s ({pct:>5.1f}%)\n"
        
        report += f"""
LLM USAGE & COSTS
-----------------
Total API Calls: {self.llm_calls_made}
  Batched Calls: {self.llm_batch_calls} ✓
  Single-Doc Calls: {self.llm_single_calls} {'✓' if self.llm_single_calls == 0 else '⚠️ SHOULD BE 0'}
Tokens Consumed:
  Input Tokens: {self.llm_tokens_input:,}
  Output Tokens: {self.llm_tokens_output:,}
  Total Tokens: {self.llm_tokens_input + self.llm_tokens_output:,}
Estimated Cost: ${self.llm_cost_estimate:.2f}
Failures: {self.llm_failures}
Timeouts: {self.llm_timeouts}

ENTITY EXTRACTION
-----------------
Total Entities: {self.total_entities_extracted}
Avg per Document: {self.avg_entities_per_doc:.1f}
Avg Confidence: {self.avg_confidence_score:.3f}
High Confidence Ratio: {self.high_confidence_ratio:.1%}
Extraction Coverage: {self.extraction_coverage:.1%}

Documents with LLM Enrichment: {self.documents_with_llm_enrichment} ({self.documents_with_llm_enrichment/self.documents_processed*100 if self.documents_processed > 0 else 0:.1f}%)
Documents Baseline Only: {self.documents_baseline_only}

Extraction Methods Used:
"""
        for method, count in sorted(self.extraction_methods_used.items(), 
                                    key=lambda x: x[1], reverse=True):
            pct = (count / self.total_entities_extracted * 100) if self.total_entities_extracted > 0 else 0
            report += f"  {method:.<40} {count:>6} ({pct:>5.1f}%)\n"
        
        report += f"""
CONFLICT DETECTION
------------------
Total Conflicts: {self.conflicts_detected}

By Severity:
"""
        for severity in ['high', 'medium', 'low']:
            count = self.conflicts_by_severity.get(severity, 0)
            report += f"  {severity.capitalize():.<20} {count:>6}\n"
        
        report += "\nBy Type:\n"
        for ctype, count in sorted(self.conflicts_by_type.items(), 
                                   key=lambda x: x[1], reverse=True):
            report += f"  {ctype:.<40} {count:>6}\n"
        
        report += f"""
RELATIONSHIPS
-------------
Total Relationships: {self.relationships_discovered}

By Type:
"""
        for rtype, count in sorted(self.relationships_by_type.items(), 
                                   key=lambda x: x[1], reverse=True):
            report += f"  {rtype:.<40} {count:>6}\n"
        
        report += f"""
CORPUS KNOWLEDGE ARTIFACTS
--------------------------
Artifacts Created: {len(self.artifacts_created)}
"""
        for artifact in self.artifacts_created:
            report += f"  ✓ {artifact}\n"
        
        report += f"""
Schema Iterations: {self.schema_iterations}
Taxonomy Terms: {self.taxonomy_terms}

INTERACTIVE ENGAGEMENT
----------------------
Clarification Questions Asked: {self.clarification_questions_asked}
User Responses Received: {self.user_responses_received}

{'='*80}
EFFICIENCY METRICS
{'='*80}
LLM Batch Efficiency: {self.llm_batch_calls / self.llm_calls_made * 100 if self.llm_calls_made > 0 else 0:.1f}% (Target: 100%)
Cost per Document: ${self.llm_cost_estimate / self.documents_processed if self.documents_processed > 0 else 0:.4f}
Avg Processing Time/Doc: {self.total_processing_time / self.documents_processed if self.documents_processed > 0 else 0:.2f}s

QUALITY INDICATORS
------------------
Extraction Coverage: {self.extraction_coverage:.1%} (Target: >95%)
High Confidence Ratio: {self.high_confidence_ratio:.1%} (Target: >80%)
Fallback Rate: {self.fallback_count / self.documents_processed * 100 if self.documents_processed > 0 else 0:.1f}% (Lower is better)

{'='*80}
"""
        return report
    
    def print_summary(self):
        """Print concise summary to console"""
        print(f"\n{'='*80}")
        print("PIPELINE SUMMARY")
        print(f"{'='*80}")
        print(f"Processed: {self.documents_processed} documents in {self.total_processing_time/60:.1f} min")
        print(f"Entities: {self.total_entities_extracted} extracted (avg {self.avg_entities_per_doc:.1f}/doc)")
        print(f"LLM Calls: {self.llm_calls_made} ({self.llm_batch_calls} batched, ${self.llm_cost_estimate:.2f})")
        print(f"Conflicts: {self.conflicts_detected} detected")
        print(f"Relationships: {self.relationships_discovered} discovered")
        print(f"Artifacts: {len(self.artifacts_created)} created")
        print(f"{'='*80}\n")
    
    def save_report(self, output_path: str):
        """Save metrics report to file"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(self.generate_report())
        print(f"✓ Metrics report saved to: {output_path}")

