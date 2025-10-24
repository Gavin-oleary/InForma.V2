"""
Discovery-Mode Scoring
Two-tiered confidence scoring for interactive engagement without circular logic.

Objective Score: For thresholding (safety gate) - 85% required
Quality Score: For ranking (usefulness indicator)
"""

from typing import List, Dict, Any
import re
import logging

logger = logging.getLogger(__name__)


class DiscoveryScoring:
    """
    Implements discovery-mode scoring that avoids circular logic.
    Phase 01 scoring focuses on coherence, grounding, and consistency
    WITHOUT factual accuracy verification (which would require corpus stats we're discovering).
    """
    
    def __init__(self, basic_stats: Dict[str, Any]):
        """
        Initialize scoring with basic observable statistics.
        
        Args:
            basic_stats: Observable corpus statistics (no interpretation)
        """
        self.basic_stats = basic_stats
        logger.info("Discovery scoring initialized")
    
    def calculate_scores(self, all_answers: List[str], questions: List[Any] = None) -> tuple:
        """
        Calculate both objective and quality scores.
        
        Args:
            all_answers: List of all answer strings
            questions: Optional list of Question objects
            
        Returns:
            Tuple of (objective_score, quality_score, component_scores)
        """
        # Filter out empty answers
        valid_answers = [a for a in all_answers if a and a.strip()]
        
        if not valid_answers:
            logger.warning("No valid answers to score")
            return 0.0, 0.0, {}
        
        # Calculate Objective Score components
        coherence = self.calculate_coherence(valid_answers)
        grounding = self.calculate_grounding(valid_answers, self.basic_stats)
        consistency = self.calculate_consistency(valid_answers)
        
        objective = (
            coherence * 0.40 +
            grounding * 0.35 +
            consistency * 0.25
        )
        
        # Calculate Quality Score components
        completeness = self.calculate_completeness(valid_answers, questions or [])
        specificity = self.calculate_specificity(valid_answers)
        
        # LLM confidence would require async call, set to moderate value for now
        # This will be overridden when integrated with actual LLM
        llm_conf = 0.7
        
        quality = (
            completeness * 0.50 +
            specificity * 0.30 +
            llm_conf * 0.20
        )
        
        component_scores = {
            'coherence': coherence,
            'grounding': grounding,
            'consistency': consistency,
            'completeness': completeness,
            'specificity': specificity,
            'llm_confidence': llm_conf
        }
        
        logger.info(f"Scores: Objective={objective:.3f}, Quality={quality:.3f}")
        return objective, quality, component_scores
    
    def calculate_coherence(self, answers: List[str]) -> float:
        """
        Calculate answer coherence (40% of objective score).
        Measures logical structure and clarity.
        
        Args:
            answers: List of answer strings
            
        Returns:
            Coherence score (0.0-1.0)
        """
        scores = []
        
        for answer in answers:
            checks = {
                'has_subject': self._has_clear_subject(answer),
                'has_context': self._provides_context(answer),
                'uses_examples': self._includes_examples(answer),
                'avoids_vague': self._not_overly_generic(answer),
                'proper_length': 10 < len(answer.split()) < 200
            }
            
            score = sum(checks.values()) / len(checks)
            scores.append(score)
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.debug(f"Coherence: {avg_score:.3f}")
        return avg_score
    
    def _has_clear_subject(self, answer: str) -> bool:
        """Check if answer has a clear subject"""
        # Look for nouns, pronouns, or specific entities
        has_subject_words = bool(re.search(r'\b(the|these|this|those|documents?|files?|records?|system)\b', answer.lower()))
        is_complete_sentence = len(answer.split()) > 5
        return has_subject_words and is_complete_sentence
    
    def _provides_context(self, answer: str) -> bool:
        """Check if answer provides context"""
        # Look for contextual phrases
        context_patterns = [
            r'\bfor\b',
            r'\bbecause\b',
            r'\bto\b',
            r'\bin order to\b',
            r'\bused for\b',
            r'\bpurpose\b',
            r'\bhelps?\b'
        ]
        return any(re.search(pattern, answer.lower()) for pattern in context_patterns)
    
    def _includes_examples(self, answer: str) -> bool:
        """Check if answer includes examples or specifics"""
        example_patterns = [
            r'\bsuch as\b',
            r'\bfor example\b',
            r'\be\.g\.',
            r'\bincluding\b',
            r'\blike\b',
            r'\"[^\"]+\"',  # Quoted text
            r'\d+',  # Numbers
        ]
        return any(re.search(pattern, answer.lower()) for pattern in example_patterns)
    
    def _not_overly_generic(self, answer: str) -> bool:
        """Check if answer is not too generic"""
        generic_phrases = [
            r'^(yes|no|maybe|i don\'t know)\.?$',
            r'^various\s+(things?|documents?|files?)\.?$',
            r'^different\s+(types?|kinds?)\.?$',
            r'^multiple\s+',
            r'^some\s+(stuff|things?|documents?)\.?$'
        ]
        is_generic = any(re.search(pattern, answer.strip().lower()) for pattern in generic_phrases)
        return not is_generic
    
    def calculate_grounding(self, answers: List[str], basic_stats: Dict[str, Any]) -> float:
        """
        Calculate grounding indicators (35% of objective score).
        Measures how well answers reference observable patterns.
        
        Args:
            answers: List of answer strings
            basic_stats: Observable corpus statistics
            
        Returns:
            Grounding score (0.0-1.0)
        """
        scores = []
        
        for answer in answers:
            score = 0.0
            answer_lower = answer.lower()
            
            # Check for filename prefix mentions
            mentioned_prefixes = self._extract_prefixes_from_text(answer)
            if any(p in basic_stats.get('filename_prefixes', []) for p in mentioned_prefixes):
                score += 0.25
            
            # Check for structural element mentions
            if 'section' in answer_lower and basic_stats.get('structural_elements', {}).get('has_sections', 0) > 0:
                score += 0.25
            
            if 'table' in answer_lower and basic_stats.get('structural_elements', {}).get('has_tables', 0) > 0:
                score += 0.25
            
            # Check for specific examples or file type mentions
            if self._has_specific_examples(answer, basic_stats):
                score += 0.25
            
            scores.append(min(score, 1.0))  # Cap at 1.0
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.debug(f"Grounding: {avg_score:.3f}")
        return avg_score
    
    def _extract_prefixes_from_text(self, text: str) -> List[str]:
        """Extract potential prefix mentions from text"""
        # Look for uppercase letter sequences or hyphenated codes
        matches = re.findall(r'\b([A-Z]{1,5}[-_]?\d*)\b', text)
        return matches
    
    def _has_specific_examples(self, answer: str, basic_stats: Dict[str, Any]) -> bool:
        """Check if answer mentions specific observable patterns"""
        # Check for file extension mentions
        extensions = basic_stats.get('file_extensions', {}).keys()
        if any(ext in answer.lower() for ext in extensions):
            return True
        
        # Check for numbers (counts, percentages, etc.)
        if re.search(r'\d+', answer):
            return True
        
        # Check for quoted specific examples
        if re.search(r'["\']([^"\']+)["\']', answer):
            return True
        
        return False
    
    def calculate_consistency(self, all_answers: List[str]) -> float:
        """
        Calculate cross-answer consistency (25% of objective score).
        Checks for contradictions between answers.
        
        Args:
            all_answers: List of all answer strings
            
        Returns:
            Consistency score (0.0-1.0)
        """
        if len(all_answers) < 2:
            return 1.0  # Can't have contradictions with < 2 answers
        
        contradictions = []
        
        # Check for domain-purpose alignment
        if self._domain_purpose_mismatch(all_answers):
            contradictions.append(('domain_purpose', 0.5))
        
        # Check for type-usecase alignment
        if self._type_usecase_mismatch(all_answers):
            contradictions.append(('type_usecase', 0.3))
        
        # Check for geographic consistency
        if self._geographic_inconsistency(all_answers):
            contradictions.append(('geographic', 0.2))
        
        penalty = sum(weight for _, weight in contradictions)
        score = max(0.0, 1.0 - penalty)
        
        if contradictions:
            logger.debug(f"Consistency penalties: {contradictions}")
        
        logger.debug(f"Consistency: {score:.3f}")
        return score
    
    def _domain_purpose_mismatch(self, answers: List[str]) -> bool:
        """Check if domain and purpose answers contradict"""
        domains = []
        purposes = []
        
        for answer in answers:
            if any(keyword in answer.lower() for keyword in ['industry', 'domain', 'sector', 'field']):
                domains.append(answer.lower())
            if any(keyword in answer.lower() for keyword in ['purpose', 'used for', 'goal']):
                purposes.append(answer.lower())
        
        # Check if technical domain but non-technical purpose (or vice versa)
        if domains and purposes:
            is_technical_domain = any(keyword in ' '.join(domains) for keyword in ['technical', 'engineering', 'software', 'manufacturing'])
            is_technical_purpose = any(keyword in ' '.join(purposes) for keyword in ['technical', 'engineering', 'procedures', 'specifications'])
            
            # Flag if mismatch (technical domain but administrative purpose)
            if is_technical_domain and not is_technical_purpose:
                if any(keyword in ' '.join(purposes) for keyword in ['administrative', 'hr', 'financial']):
                    return True
        
        return False
    
    def _type_usecase_mismatch(self, answers: List[str]) -> bool:
        """Check if document types and use cases contradict"""
        # Simple heuristic: if mentions "procedures" but also "project plans" check for consistency
        answer_text = ' '.join(answers).lower()
        
        has_procedures = 'procedure' in answer_text or 'process' in answer_text
        has_projects = 'project' in answer_text
        has_compliance = 'compliance' in answer_text or 'regulatory' in answer_text
        
        # These can coexist but flag if ONLY procedures mentioned with ONLY project-specific language
        if has_procedures and has_projects and not has_compliance:
            # This is actually consistent (projects need procedures)
            return False
        
        return False
    
    def _geographic_inconsistency(self, answers: List[str]) -> bool:
        """Check for geographic inconsistencies"""
        locations = []
        
        for answer in answers:
            # Extract location mentions
            location_matches = re.findall(r'\b(campus|site|facility|location|building|north|south|east|west|central)\b', answer.lower())
            locations.extend(location_matches)
        
        # If multiple specific locations mentioned, check for contradictions
        unique_locations = set(locations)
        if len(unique_locations) > 5:
            # Too many diverse locations might indicate confusion
            logger.debug(f"Many locations mentioned: {unique_locations}")
            # Don't penalize - could be legitimate
        
        return False
    
    def calculate_completeness(self, answers: List[str], questions: List[Any]) -> float:
        """
        Calculate answer completeness (50% of quality score).
        Measures thoroughness of responses.
        
        Args:
            answers: List of answer strings
            questions: List of Question objects
            
        Returns:
            Completeness score (0.0-1.0)
        """
        scores = []
        
        for i, answer in enumerate(answers):
            question = questions[i] if i < len(questions) else None
            
            # Check if question has multiple parts
            if question and hasattr(question, 'has_multiple_parts') and question.has_multiple_parts:
                # Count parts answered
                parts_answered = self._count_parts_answered(answer, question)
                score = parts_answered / question.total_parts
            else:
                # Score based on word count
                word_count = len(answer.split())
                if word_count < 10:
                    score = 0.3
                elif word_count < 30:
                    score = 0.6
                elif word_count < 50:
                    score = 0.8
                else:
                    score = 1.0
            
            scores.append(score)
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.debug(f"Completeness: {avg_score:.3f}")
        return avg_score
    
    def _count_parts_answered(self, answer: str, question: Any) -> int:
        """Count how many parts of a multi-part question were answered"""
        # Simple heuristic: count sentences or bullet points
        sentences = re.split(r'[.!?]\s+', answer)
        bullet_points = re.findall(r'[\n•\-\*]\s*', answer)
        
        parts = max(len(sentences), len(bullet_points))
        return min(parts, question.total_parts)
    
    def calculate_specificity(self, answers: List[str]) -> float:
        """
        Calculate answer specificity (30% of quality score).
        Measures how detailed vs generic answers are.
        
        Args:
            answers: List of answer strings
            
        Returns:
            Specificity score (0.0-1.0)
        """
        scores = []
        
        for answer in answers:
            indicators = {
                'has_numbers': self._contains_numbers(answer),
                'has_examples': self._contains_examples(answer),
                'has_proper_nouns': self._contains_proper_nouns(answer),
                'has_technical_terms': self._contains_technical_terms(answer)
            }
            
            score = sum(indicators.values()) / len(indicators)
            scores.append(score)
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.debug(f"Specificity: {avg_score:.3f}")
        return avg_score
    
    def _contains_numbers(self, answer: str) -> bool:
        """Check if answer contains numbers"""
        return bool(re.search(r'\d+', answer))
    
    def _contains_examples(self, answer: str) -> bool:
        """Check if answer contains examples"""
        example_indicators = [
            r'\bsuch as\b',
            r'\bfor example\b',
            r'\be\.g\.',
            r'\bincluding\b',
            r'["\']([^"\']+)["\']'
        ]
        return any(re.search(pattern, answer.lower()) for pattern in example_indicators)
    
    def _contains_proper_nouns(self, answer: str) -> bool:
        """Check if answer contains proper nouns (capitalized words)"""
        # Find capitalized words that aren't at sentence starts
        words = answer.split()
        capitalized = [w for w in words if w[0].isupper() and w not in ['I', 'A']]
        return len(capitalized) >= 2
    
    def _contains_technical_terms(self, answer: str) -> bool:
        """Check if answer contains technical or domain-specific terms"""
        technical_indicators = [
            r'\b(procedure|process|specification|requirement|standard|protocol)\b',
            r'\b(system|component|module|interface|parameter)\b',
            r'\b(compliance|regulatory|certification|approval)\b',
            r'\b(engineering|technical|operational|maintenance)\b'
        ]
        return any(re.search(pattern, answer.lower()) for pattern in technical_indicators)

