"""
Pipeline Phases
Sequential modular phases for document analysis
"""

from .phase_00_preprocessing import run_preprocessing
from .phase_01_schema_discovery import run_schema_discovery
from .phase_02_interactive_engagement import run_interactive_engagement
from .phase_03_baseline_extraction import run_baseline_extraction
from .phase_04_llm_enrichment import run_llm_enrichment
from .phase_05_artifact_creation import run_artifact_creation
from .phase_07_conflict_detection import run_conflict_detection
from .phase_08_knowledge_graph import run_knowledge_graph
from .phase_09_generate_reports import run_generate_reports

__all__ = [
    "run_preprocessing",
    "run_schema_discovery",
    "run_interactive_engagement",
    "run_baseline_extraction",
    "run_llm_enrichment",
    "run_artifact_creation",
    "run_conflict_detection",
    "run_knowledge_graph",
    "run_generate_reports",
]

