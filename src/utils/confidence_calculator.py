"""
Confidence Calculator with Provenance Tracking
Calculates dynamic confidence scores based on multiple signals
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime
import re


@dataclass
class EntityProvenance:
    """Tracks how an entity was extracted and all supporting evidence"""
    
    method: str  # 'filename', 'keyword_match', 'llm_batch', 'pattern', etc.
    base_confidence: float
    boosters: Dict[str, float] = field(default_factory=dict)
    extracted_at: datetime = field(default_factory=datetime.now)
    document_position: Optional[int] = None
    surrounding_context: Optional[str] = None
    matched_pattern: Optional[str] = None
    co_occurring_entities: List[str] = field(default_factory=list)
    validation_checks: Dict[str, bool] = field(default_factory=dict)


class ConfidenceCalculator:
    """
    Calculates entity confidence scores based on multiple signals
    and tracks full provenance for transparency and debugging
    """
    
    # Base confidence scores by extraction method
    BASE_CONFIDENCE = {
        'filename': 0.95,  # High - structured metadata
        'pattern_match': 0.90,  # High - regex matches
        'keyword_match': 0.75,  # Medium-high - taxonomy match
        'llm_batch': 0.85,  # High - LLM extraction
        'llm_single': 0.80,  # Medium-high - single doc LLM
        'inference': 0.60,  # Medium - inferred from context
        'co_occurrence': 0.50,  # Medium-low - statistical association
    }
    
    def __init__(self):
        self.confidence_history = []
    
    def calculate_confidence(
        self,
        entity_text: str,
        extraction_method: str,
        document_content: str,
        existing_entities: List[Dict] = None,
        taxonomy: Dict = None,
        **kwargs
    ) -> tuple[float, EntityProvenance]:
        """
        Calculate final confidence score with full provenance tracking
        
        Returns: (final_confidence, provenance_object)
        """
        
        # Get base confidence for method
        base_confidence = self.BASE_CONFIDENCE.get(
            extraction_method, 
            0.50  # Default for unknown methods
        )
        
        # Initialize provenance
        provenance = EntityProvenance(
            method=extraction_method,
            base_confidence=base_confidence,
            document_position=kwargs.get('position'),
            surrounding_context=kwargs.get('context'),
            matched_pattern=kwargs.get('pattern')
        )
        
        # Apply boosters
        boosters = {}
        
        # 1. Context boost - entity appears in meaningful context
        context_boost = self._calculate_context_boost(
            entity_text, document_content, extraction_method
        )
        if context_boost > 0:
            boosters['context'] = context_boost
        
        # 2. Frequency boost - entity appears multiple times
        frequency_boost = self._calculate_frequency_boost(
            entity_text, document_content
        )
        if frequency_boost > 0:
            boosters['frequency'] = frequency_boost
        
        # 3. Co-occurrence boost - entity appears with related entities
        if existing_entities:
            co_occurrence_boost, co_occurring = self._calculate_co_occurrence_boost(
                entity_text, existing_entities, document_content
            )
            if co_occurrence_boost > 0:
                boosters['co_occurrence'] = co_occurrence_boost
                provenance.co_occurring_entities = co_occurring
        
        # 4. Taxonomy validation boost - entity matches known taxonomy
        if taxonomy:
            taxonomy_boost = self._calculate_taxonomy_boost(
                entity_text, taxonomy, extraction_method
            )
            if taxonomy_boost > 0:
                boosters['taxonomy_validation'] = taxonomy_boost
        
        # 5. Pattern strength boost - strong regex/pattern match
        if kwargs.get('pattern_strength'):
            boosters['pattern_strength'] = kwargs['pattern_strength']
        
        # 6. Capitalization boost - proper capitalization suggests named entity
        cap_boost = self._calculate_capitalization_boost(entity_text)
        if cap_boost > 0:
            boosters['capitalization'] = cap_boost
        
        # Calculate final confidence (max 0.99, never 1.0)
        provenance.boosters = boosters
        total_boost = sum(boosters.values())
        final_confidence = min(0.99, base_confidence + total_boost)
        
        # Apply penalties if needed
        penalties = self._calculate_penalties(entity_text, document_content)
        final_confidence = max(0.01, final_confidence - sum(penalties.values()))
        
        # Track history
        self.confidence_history.append({
            'entity': entity_text,
            'method': extraction_method,
            'base': base_confidence,
            'boosters': boosters,
            'penalties': penalties,
            'final': final_confidence
        })
        
        return final_confidence, provenance
    
    def _calculate_context_boost(
        self, 
        entity_text: str, 
        content: str, 
        method: str
    ) -> float:
        """
        Boost confidence if entity appears in meaningful context
        
        Examples of strong context:
        - "Department: Engineering"
        - "managed by {entity}"
        - "according to {entity}"
        """
        
        boost = 0.0
        entity_lower = entity_text.lower()
        content_lower = content.lower()
        
        # Strong context patterns
        strong_patterns = [
            rf'department:\s*{re.escape(entity_lower)}',
            rf'{re.escape(entity_lower)}\s+department',
            rf'managed\s+by\s+{re.escape(entity_lower)}',
            rf'according\s+to\s+{re.escape(entity_lower)}',
            rf'{re.escape(entity_lower)}\s+shall',
            rf'{re.escape(entity_lower)}\s+must',
            rf'per\s+{re.escape(entity_lower)}',
            rf'see\s+{re.escape(entity_lower)}',
            rf'reference:\s*{re.escape(entity_lower)}',
        ]
        
        for pattern in strong_patterns:
            if re.search(pattern, content_lower):
                boost += 0.05
        
        # Cap boost
        return min(0.15, boost)
    
    def _calculate_frequency_boost(
        self, 
        entity_text: str, 
        content: str
    ) -> float:
        """
        Boost confidence based on frequency of appearance
        More mentions = higher confidence it's a real entity
        """
        
        entity_lower = entity_text.lower()
        content_lower = content.lower()
        
        # Count occurrences (whole word matches only)
        pattern = rf'\b{re.escape(entity_lower)}\b'
        occurrences = len(re.findall(pattern, content_lower))
        
        if occurrences <= 1:
            return 0.0
        elif occurrences == 2:
            return 0.03
        elif occurrences == 3:
            return 0.05
        elif occurrences >= 4:
            return 0.08
        
        return 0.0
    
    def _calculate_co_occurrence_boost(
        self,
        entity_text: str,
        existing_entities: List[Dict],
        content: str
    ) -> tuple[float, List[str]]:
        """
        Boost confidence if entity co-occurs with other known entities
        Related entities appearing together validates extraction
        """
        
        boost = 0.0
        co_occurring = []
        
        # Find entities that appear near this one (within 500 chars)
        entity_lower = entity_text.lower()
        content_lower = content.lower()
        
        # Find all positions of this entity
        positions = [m.start() for m in re.finditer(
            rf'\b{re.escape(entity_lower)}\b', 
            content_lower
        )]
        
        if not positions:
            return 0.0, []
        
        # Check if other entities appear nearby
        for other_entity in existing_entities:
            other_text = other_entity.get('text', '').lower()
            if other_text == entity_lower:
                continue
            
            # Check if other entity is near any occurrence
            for pos in positions:
                window_start = max(0, pos - 250)
                window_end = min(len(content_lower), pos + 250)
                window = content_lower[window_start:window_end]
                
                if other_text in window:
                    co_occurring.append(other_entity.get('text'))
                    boost += 0.02
                    break
        
        return min(0.10, boost), list(set(co_occurring))
    
    def _calculate_taxonomy_boost(
        self,
        entity_text: str,
        taxonomy: Dict,
        method: str
    ) -> float:
        """
        Boost confidence if entity is validated against known taxonomy
        """
        
        # If already extracted via taxonomy, no additional boost
        if method in ['keyword_match', 'taxonomy']:
            return 0.0
        
        entity_lower = entity_text.lower()
        
        # Check if entity matches taxonomy
        for category, terms in taxonomy.items():
            if isinstance(terms, dict):
                # New taxonomy format with keywords
                keywords = terms.get('keywords', [])
                if entity_lower in [k.lower() for k in keywords]:
                    return 0.10
            elif isinstance(terms, list):
                # Old taxonomy format
                if entity_lower in [t.lower() for t in terms]:
                    return 0.10
        
        return 0.0
    
    def _calculate_capitalization_boost(self, entity_text: str) -> float:
        """
        Boost for proper capitalization (suggests named entity)
        """
        
        # All caps (acronym) or Title Case suggests proper noun
        if entity_text.isupper() and len(entity_text) >= 2:
            return 0.03  # Acronym boost
        
        if entity_text.istitle():
            return 0.02  # Title case boost
        
        return 0.0
    
    def _calculate_penalties(
        self,
        entity_text: str,
        content: str
    ) -> Dict[str, float]:
        """
        Apply penalties that reduce confidence
        """
        
        penalties = {}
        
        # Very short entities are less reliable
        if len(entity_text) < 2:
            penalties['too_short'] = 0.20
        
        # Very long entities might be extraction errors
        if len(entity_text) > 50:
            penalties['too_long'] = 0.15
        
        # All lowercase might be common word, not entity
        if entity_text.islower() and len(entity_text) > 3:
            penalties['all_lowercase'] = 0.05
        
        # Contains special chars (might be extraction error)
        if re.search(r'[^\w\s\-&/.]', entity_text):
            penalties['special_chars'] = 0.10
        
        return penalties
    
    def get_confidence_explanation(
        self,
        entity_text: str,
        confidence: float,
        provenance: EntityProvenance
    ) -> str:
        """
        Generate human-readable explanation of confidence score
        """
        
        explanation = f"Entity: '{entity_text}' - Confidence: {confidence:.3f}\n"
        explanation += f"  Base ({provenance.method}): {provenance.base_confidence:.3f}\n"
        
        if provenance.boosters:
            explanation += "  Boosters:\n"
            for booster, value in provenance.boosters.items():
                explanation += f"    + {booster}: +{value:.3f}\n"
        
        if provenance.co_occurring_entities:
            explanation += f"  Co-occurs with: {', '.join(provenance.co_occurring_entities[:3])}\n"
        
        if provenance.surrounding_context:
            explanation += f"  Context: ...{provenance.surrounding_context[:100]}...\n"
        
        return explanation
    
    def validate_entity(
        self,
        entity_text: str,
        entity_type: str,
        confidence: float,
        min_confidence: float = 0.70
    ) -> bool:
        """
        Validate if entity should be included based on confidence threshold
        """
        
        # Check minimum confidence
        if confidence < min_confidence:
            return False
        
        # Check basic validity
        if not entity_text or not entity_text.strip():
            return False
        
        if len(entity_text.strip()) < 2:
            return False
        
        return True
    
    def get_statistics(self) -> Dict:
        """Get statistics about confidence calculations"""
        
        if not self.confidence_history:
            return {
                'total_calculations': 0,
                'avg_confidence': 0.0,
                'avg_boost': 0.0
            }
        
        confidences = [h['final'] for h in self.confidence_history]
        boosts = [sum(h['boosters'].values()) for h in self.confidence_history]
        
        return {
            'total_calculations': len(self.confidence_history),
            'avg_confidence': sum(confidences) / len(confidences),
            'avg_boost': sum(boosts) / len(boosts),
            'min_confidence': min(confidences),
            'max_confidence': max(confidences),
            'methods_used': list(set(h['method'] for h in self.confidence_history))
        }

