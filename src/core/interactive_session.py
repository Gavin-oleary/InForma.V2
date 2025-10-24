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
        # This will be implemented in Task 2.3
        # For now, return placeholder
        logger.info("Generating broad questions (placeholder)")
        return []
    
    async def generate_followup_questions(self) -> List[Question]:
        """
        Generate targeted questions based on knowledge gaps.
        
        Returns:
            List of 2-3 specific questions
        """
        # This will be implemented in Task 2.3
        # For now, return placeholder
        logger.info("Generating follow-up questions (placeholder)")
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
        Update purpose and structural narratives.
        This will be implemented in Task 2.5
        """
        # Placeholder for now
        pass
    
    async def calculate_scores(self, answers: List[str]):
        """
        Calculate two-tiered scores (Objective + Quality).
        This will be implemented in Task 2.4
        """
        # Placeholder for now
        self.objective_score = 0.5
        self.quality_score = 0.5
    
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
        This will be implemented in Task 2.7
        
        Returns:
            True if should exit, False if should continue
        """
        # Placeholder for now
        return False
    
    def display_progress(self):
        """
        Display session state with scores and narratives.
        This will be implemented in Task 2.6
        """
        # Placeholder for now
        print(f"\n--- Iteration {self.iteration}/{self.max_iterations} ---")

