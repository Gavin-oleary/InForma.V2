"""
Interactive Session Pattern
Real-time Q&A loop with two-tiered discovery-mode scoring
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class Question:
    """Represents a question in the interactive session"""
    question: str
    context: str
    suggested_answers: List[str] = field(default_factory=list)
    has_multiple_parts: bool = False
    total_parts: int = 1


@dataclass
class CorpusKnowledge:
    """Stores accumulated corpus understanding"""
    corpus_purpose: str = ""
    domain: str = ""
    primary_doc_types: List[str] = field(default_factory=list)
    organizational_structure: str = ""
    key_entities: List[str] = field(default_factory=list)
    geographic_scope: List[str] = field(default_factory=list)
    understanding_confidence: float = 0.0
    qa_history: List[Dict[str, Any]] = field(default_factory=list)


class InteractiveSession:
    """
    Manages interactive Q&A loop with real-time scoring.
    Implements discovery-mode confidence scoring without circular logic.
    """
    
    def __init__(self, documents: List[Any], llm_caller: Any, basic_stats: Dict[str, Any]):
        """
        Initialize interactive session.
        
        Args:
            documents: List of Document objects
            llm_caller: LLM service for generating questions and processing answers
            basic_stats: Observable corpus statistics (from Phase 00)
        """
        self.documents = documents
        self.llm_caller = llm_caller
        self.basic_stats = basic_stats
        
        # Session state
        self.iteration = 1
        self.max_iterations = 10
        self.qa_history = []
        
        # Scores (two-tiered)
        self.objective_score = 0.0  # For thresholding (safety gate)
        self.quality_score = 0.0    # For ranking
        
        # Component scores (for diagnostics)
        self.coherence_score = 0.0
        self.grounding_score = 0.0
        self.consistency_score = 0.0
        self.completeness_score = 0.0
        self.specificity_score = 0.0
        self.llm_confidence = 0.0
        
        # Narratives
        self.purpose_narrative = ""
        self.structural_narrative = ""
        
        # Corpus knowledge accumulation
        self.corpus_knowledge = CorpusKnowledge()
        
        # Questions
        self.questions = []
        self.answered_count = 0
        self.total_count = 0
        
        logger.info("Interactive session initialized")
    
    async def run_session(self) -> CorpusKnowledge:
        """
        Main interactive loop.
        
        Returns:
            CorpusKnowledge with accumulated understanding
        """
        print("\n🤖 Interactive Corpus Understanding Session")
        print("="*80)
        print("This session helps build understanding of your document corpus.")
        print("Answer questions based on your knowledge of the documents.")
        print("="*80)
        
        while not self.should_exit():
            # Display progress
            self.display_progress()
            
            # Generate questions
            questions = await self.generate_questions()
            self.questions = questions  # Store for should_exit check
            
            if not questions:
                logger.info("No more questions to ask")
                break
            
            # Collect answers
            answers = self.collect_answers(questions)
            
            # Update understanding
            await self.update_understanding(questions, answers)
            
            # Check exit conditions
            if self.check_threshold():
                break
            
            self.iteration += 1
        
        # Finalize corpus knowledge
        self.corpus_knowledge.understanding_confidence = self.objective_score
        self.corpus_knowledge.qa_history = self.qa_history
        
        logger.info(f"Interactive session complete. Objective score: {self.objective_score:.2f}")
        return self.corpus_knowledge
    
    async def generate_questions(self) -> List[Question]:
        """
        Generate questions based on current iteration.
        
        Returns:
            List of Question objects
        """
        if self.iteration == 1:
            # Broad exploratory questions
            return await self.generate_broad_questions()
        else:
            # Targeted follow-up questions
            return await self.generate_followup_questions()
    
    async def generate_broad_questions(self) -> List[Question]:
        """
        Generate initial high-level questions based on observable patterns.
        
        Returns:
            List of 3-5 broad questions
        """
        logger.info("Generating broad questions based on corpus statistics")
        
        # Build context from observable statistics
        stats_summary = self._build_stats_summary()
        
        prompt = f"""You are analyzing a document corpus to understand its purpose and structure.

Observable Statistics:
- Total documents: {self.basic_stats['total_documents']}
- File types: {', '.join(f"{ext} ({count})" for ext, count in list(self.basic_stats['file_extensions'].items())[:5])}
- Common filename prefixes: {', '.join(self.basic_stats['filename_prefixes'][:8])}
- Average document length: {self.basic_stats['structural_elements']['avg_word_count']:.0f} words
- Documents with sections: {self.basic_stats['structural_elements']['docs_with_sections_pct']:.1f}%
- Documents with tables: {self.basic_stats['structural_elements']['docs_with_tables_pct']:.1f}%

Generate 3-5 broad, high-level questions to understand:
1. The overall PURPOSE of this document collection
2. The DOMAIN or INDUSTRY it belongs to
3. The PRIMARY DOCUMENT TYPES and their uses
4. The ORGANIZATIONAL STRUCTURE (departments, divisions, locations)

Make questions specific to the observable patterns above.
Format: Return ONLY a JSON array of objects with "question", "context", and "suggested_answers" (optional) fields.

Example:
[
  {{"question": "What is the primary purpose of this document collection?", 
    "context": "Based on {self.basic_stats['total_documents']} documents with common prefixes like X, Y, Z",
    "suggested_answers": ["Technical documentation", "Procedures and policies", "Project records"]}},
  ...
]
"""
        
        try:
            # Call LLM to generate questions
            response = await self.llm_caller.call_llm(prompt, max_tokens=1000, temperature=0.7)
            
            # Parse JSON response
            import json
            questions_data = json.loads(response)
            
            questions = []
            for q_data in questions_data[:5]:  # Limit to 5
                question = Question(
                    question=q_data.get('question', ''),
                    context=q_data.get('context', ''),
                    suggested_answers=q_data.get('suggested_answers', [])
                )
                questions.append(question)
            
            self.total_count += len(questions)
            logger.info(f"Generated {len(questions)} broad questions")
            return questions
            
        except Exception as e:
            logger.error(f"Failed to generate questions: {e}")
            # Fallback to default questions
            return self._get_fallback_questions()
    
    def _build_stats_summary(self) -> str:
        """Build a concise summary of corpus statistics"""
        summary = []
        summary.append(f"{self.basic_stats['total_documents']} documents")
        
        if self.basic_stats['filename_prefixes']:
            summary.append(f"Prefixes: {', '.join(self.basic_stats['filename_prefixes'][:5])}")
        
        return "; ".join(summary)
    
    def _get_fallback_questions(self) -> List[Question]:
        """Return fallback questions if LLM fails"""
        return [
            Question(
                question="What is the primary purpose of this document collection?",
                context=f"Based on {self.basic_stats['total_documents']} documents",
                suggested_answers=["Technical procedures", "Project documentation", "Regulatory compliance", "Training materials"]
            ),
            Question(
                question="What industry or domain do these documents belong to?",
                context="Consider the content, terminology, and structure",
                suggested_answers=["Manufacturing", "Healthcare", "Finance", "Government", "Technology"]
            ),
            Question(
                question="What are the main types of documents in this collection?",
                context=f"File types: {', '.join(self.basic_stats['file_extensions'].keys())}",
                suggested_answers=[]
            )
        ]
    
    async def generate_followup_questions(self) -> List[Question]:
        """
        Generate targeted questions based on knowledge gaps.
        
        Returns:
            List of 2-3 specific questions
        """
        logger.info("Generating follow-up questions based on knowledge gaps")
        
        # Identify knowledge gaps
        gaps = self.identify_knowledge_gaps()
        
        if not gaps:
            logger.info("No knowledge gaps identified - session complete")
            return []
        
        # Build current understanding summary
        understanding_summary = f"""Current Understanding:
- Purpose: {self.purpose_narrative or '[Not yet determined]'}
- Structure: {self.structural_narrative or '[Not yet determined]'}
- Domain: {self.corpus_knowledge.domain or '[Unknown]'}
- Document Types: {', '.join(self.corpus_knowledge.primary_doc_types) if self.corpus_knowledge.primary_doc_types else '[Unknown]'}
- Previous Answers: {len(self.qa_history)}"""
        
        prompt = f"""You are helping to clarify understanding of a document corpus.

{understanding_summary}

Knowledge Gaps Identified:
{chr(10).join(f"- {gap}" for gap in gaps)}

Generate 2-3 specific, targeted questions to fill these gaps.
Focus on:
1. Clarifying unclear or missing information
2. Resolving ambiguities in previous answers
3. Deepening understanding of key aspects

Format: Return ONLY a JSON array of objects with "question" and "context" fields.

Example:
[
  {{"question": "What specific departments or divisions use these documents?", 
    "context": "To understand organizational structure"}},
  ...
]
"""
        
        try:
            # Call LLM to generate follow-up questions
            response = await self.llm_caller.call_llm(prompt, max_tokens=800, temperature=0.6)
            
            # Parse JSON response
            import json
            questions_data = json.loads(response)
            
            questions = []
            for q_data in questions_data[:3]:  # Limit to 3
                question = Question(
                    question=q_data.get('question', ''),
                    context=q_data.get('context', ''),
                    suggested_answers=q_data.get('suggested_answers', [])
                )
                questions.append(question)
            
            self.total_count += len(questions)
            logger.info(f"Generated {len(questions)} follow-up questions")
            return questions
            
        except Exception as e:
            logger.error(f"Failed to generate follow-up questions: {e}")
            # No fallback - return empty to end session
            return []
    
    def identify_knowledge_gaps(self) -> List[str]:
        """
        Analyze current understanding to identify gaps.
        
        Returns:
            List of knowledge gap descriptions
        """
        gaps = []
        
        if not self.corpus_knowledge.corpus_purpose:
            gaps.append("corpus_purpose_unclear")
        
        if not self.corpus_knowledge.domain:
            gaps.append("domain_unspecified")
        
        if not self.corpus_knowledge.primary_doc_types:
            gaps.append("doc_types_unknown")
        
        if not self.corpus_knowledge.organizational_structure:
            gaps.append("org_structure_unclear")
        
        return gaps
    
    def collect_answers(self, questions: List[Question]) -> List[str]:
        """
        Present questions and collect answers from user.
        
        Args:
            questions: List of Question objects
            
        Returns:
            List of answer strings
        """
        answers = []
        
        for i, q in enumerate(questions, 1):
            print(f"\n❓ Question {i}/{len(questions)}:")
            print(f"\n{q.question}")
            
            if q.context:
                print(f"\n💡 Context: {q.context}")
            
            if q.suggested_answers:
                print("\nSuggested answers:")
                for j, suggestion in enumerate(q.suggested_answers, 1):
                    print(f"  {j}. {suggestion}")
            
            answer = input("\nYour answer: ").strip()
            answers.append(answer)
            self.answered_count += 1
        
        return answers
    
    async def update_understanding(self, questions: List[Question], answers: List[str]):
        """
        Process answers and update corpus understanding.
        
        Args:
            questions: List of Question objects
            answers: List of answer strings
        """
        # Store Q&A in history
        for q, a in zip(questions, answers):
            self.qa_history.append({
                'iteration': self.iteration,
                'question': q.question,
                'answer': a
            })
        
        # Update narratives
        await self.update_narratives(questions, answers)
        
        # Calculate scores
        await self.calculate_scores(answers)
        
        # Extract corpus knowledge from answers
        await self.extract_corpus_knowledge(answers)
        
        logger.info(f"Iteration {self.iteration}: Objective={self.objective_score:.2f}, Quality={self.quality_score:.2f}")
    
    async def update_narratives(self, questions: List[Question], answers: List[str]):
        """
        Update purpose and structural narratives using NarrativeManager.
        """
        from src.core.narrative_manager import NarrativeManager
        
        # Initialize narrative manager if needed
        if not hasattr(self, 'narrative_manager'):
            self.narrative_manager = NarrativeManager(self.llm_caller)
        
        # Update narratives for each Q&A pair
        for q, a in zip(questions, answers):
            if not a or not a.strip():
                continue
            
            try:
                result = await self.narrative_manager.update_narratives(
                    new_answer=a,
                    question=q.question,
                    iteration=self.iteration,
                    current_purpose=self.purpose_narrative,
                    current_structural=self.structural_narrative
                )
                
                self.purpose_narrative = result['purpose']
                self.structural_narrative = result['structural']
                
            except Exception as e:
                logger.error(f"Failed to update narrative: {e}")
                # Continue with current narratives
                pass
    
    async def calculate_scores(self, answers: List[str]):
        """
        Calculate two-tiered scores (Objective + Quality).
        Uses discovery-mode scoring to avoid circular logic.
        """
        from src.utils.discovery_scoring import DiscoveryScoring
        
        # Initialize scorer if not already done
        if not hasattr(self, 'scorer'):
            self.scorer = DiscoveryScoring(self.basic_stats)
        
        # Calculate scores
        objective, quality, components = self.scorer.calculate_scores(
            all_answers=self.qa_history_answers(),
            questions=self.questions
        )
        
        # Update scores
        self.objective_score = objective
        self.quality_score = quality
        
        # Update component scores
        self.coherence_score = components.get('coherence', 0.0)
        self.grounding_score = components.get('grounding', 0.0)
        self.consistency_score = components.get('consistency', 0.0)
        self.completeness_score = components.get('completeness', 0.0)
        self.specificity_score = components.get('specificity', 0.0)
        self.llm_confidence = components.get('llm_confidence', 0.0)
    
    def qa_history_answers(self) -> List[str]:
        """Extract just the answers from QA history"""
        return [qa['answer'] for qa in self.qa_history]
    
    async def extract_corpus_knowledge(self, answers: List[str]):
        """
        Extract structured knowledge from answers.
        """
        # Simple extraction for now - will be enhanced with LLM
        for answer in answers:
            if not answer:
                continue
            
            # Update corpus purpose if mentioned
            if 'purpose' in answer.lower() or 'used for' in answer.lower():
                if not self.corpus_knowledge.corpus_purpose:
                    self.corpus_knowledge.corpus_purpose = answer[:200]
            
            # Update domain if mentioned
            if any(keyword in answer.lower() for keyword in ['industry', 'domain', 'sector', 'field']):
                if not self.corpus_knowledge.domain:
                    self.corpus_knowledge.domain = answer[:100]
    
    def should_exit(self) -> bool:
        """
        Check if session should exit.
        
        Returns:
            True if should exit, False otherwise
        """
        # Exit if max iterations reached
        if self.iteration > self.max_iterations:
            logger.info(f"Max iterations ({self.max_iterations}) reached")
            return True
        
        # Exit if no questions generated
        if self.iteration > 1 and not self.questions:
            logger.info("No more questions to ask")
            return True
        
        return False
    
    def check_threshold(self) -> bool:
        """
        Check if objective threshold is met and prompt user.
        Provides guidance on how to improve scores if below threshold.
        
        Returns:
            True if should exit, False if should continue
        """
        THRESHOLD = 0.85
        
        if self.objective_score >= THRESHOLD:
            # Met threshold - offer to continue or proceed
            print(f"\n{'='*80}")
            print(f"✅ Objective threshold reached! ({self.objective_score:.1%})")
            print(f"   Quality score: {self.quality_score:.1%}")
            print(f"{'='*80}")
            print("\nOptions:")
            print("  [c] Continue for higher quality (recommended if quality < 80%)")
            print("  [p] Proceed to next phase")
            print(f"{'='*80}")
            
            choice = input("\nYour choice [p/c]: ").strip().lower()
            return choice != 'c'
        
        else:
            # Below threshold - suggest improvements
            gap = THRESHOLD - self.objective_score
            print(f"\n{'='*80}")
            print(f"⚠️  Objective score: {self.objective_score:.1%} (Threshold: 85%)")
            print(f"   Gap: {gap:.1%} remaining")
            print(f"{'='*80}")
            
            # Suggest improvements
            suggestions = self.suggest_improvements()
            if suggestions:
                print(f"\n💡 Suggestions to improve score:")
                for i, suggestion in enumerate(suggestions, 1):
                    print(f"   {i}. {suggestion}")
            
            print(f"\n{'='*80}")
            print("\nOptions:")
            print("  [c] Continue with more questions")
            print("  [s] Skip to next phase (not recommended)")
            print(f"{'='*80}")
            
            choice = input("\nYour choice [c/s]: ").strip().lower()
            return choice == 's'
    
    def suggest_improvements(self) -> List[str]:
        """
        Analyze component scores and suggest specific actions.
        
        Returns:
            List of improvement suggestions
        """
        suggestions = []
        
        # Check individual components
        if self.coherence_score < 0.7:
            suggestions.append("Provide more complete, well-structured answers with clear context")
        
        if self.grounding_score < 0.7:
            suggestions.append("Reference specific document names, prefixes, or patterns you observe")
        
        if self.consistency_score < 0.7:
            suggestions.append("Review previous answers for potential contradictions")
        
        if self.completeness_score < 0.7:
            suggestions.append("Give more detailed answers (aim for 30-50 words minimum)")
        
        if self.specificity_score < 0.7:
            suggestions.append("Include specific examples, numbers, or technical terms")
        
        if not suggestions:
            suggestions.append("Answer remaining questions to build more comprehensive understanding")
        
        return suggestions
    
    def display_progress(self):
        """
        Display session state with scores and narratives.
        Shows real-time feedback with progress bars and evolving understanding.
        """
        print(f"\n{'='*80}")
        print(f"🤖 INTERACTIVE CORPUS UNDERSTANDING - Iteration {self.iteration}/{self.max_iterations}")
        print(f"{'='*80}")
        
        # Progress bars
        obj_bar = self.make_progress_bar(self.objective_score)
        qual_bar = self.make_progress_bar(self.quality_score)
        
        print(f"\n📊 PROGRESS METRICS:")
        print(f"  Objective Score: {obj_bar} {self.objective_score:.0%} (Threshold: 85%)")
        print(f"  Quality Score:   {qual_bar} {self.quality_score:.0%}")
        print(f"  Questions:       {self.answered_count}/{self.total_count} answered")
        
        # Component scores (diagnostic)
        if self.coherence_score > 0:
            print(f"\n  Component Breakdown:")
            print(f"    • Coherence:    {self.coherence_score:.1%}")
            print(f"    • Grounding:    {self.grounding_score:.1%}")
            print(f"    • Consistency:  {self.consistency_score:.1%}")
            print(f"    • Completeness: {self.completeness_score:.1%}")
            print(f"    • Specificity:  {self.specificity_score:.1%}")
        
        # Narratives
        print(f"\n📚 EVOLVING UNDERSTANDING:")
        print(f"\n  Purpose Narrative:")
        purpose_text = self.purpose_narrative or "[Building...]"
        print(self.wrap_text(purpose_text, prefix="    ", width=76))
        
        print(f"\n  Structural Narrative:")
        structural_text = self.structural_narrative or "[Building...]"
        print(self.wrap_text(structural_text, prefix="    ", width=76))
        
        print(f"\n{'='*80}\n")
    
    def make_progress_bar(self, score: float, length: int = 10) -> str:
        """
        Create visual progress bar.
        
        Args:
            score: Score value (0.0-1.0)
            length: Bar length in characters
            
        Returns:
            Progress bar string
        """
        filled = int(score * length)
        return f"[{'█' * filled}{'░' * (length - filled)}]"
    
    def wrap_text(self, text: str, prefix: str = "  ", width: int = 78) -> str:
        """
        Wrap text for display.
        
        Args:
            text: Text to wrap
            prefix: Prefix for each line
            width: Maximum width
            
        Returns:
            Wrapped text
        """
        import textwrap
        wrapper = textwrap.TextWrapper(
            width=width - len(prefix),
            initial_indent=prefix,
            subsequent_indent=prefix
        )
        return wrapper.fill(text)

