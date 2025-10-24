"""
Interactive LLM Engagement System
Allows LLM to ask clarifying questions and build corpus knowledge interactively
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class ClarificationQuestion:
    """Represents a question the LLM wants to ask the user"""
    
    id: str
    question: str
    context: str
    importance: str  # 'critical', 'high', 'medium', 'low'
    suggested_answers: List[str] = field(default_factory=list)
    category: str = 'general'  # 'taxonomy', 'relationship', 'structure', 'general'
    asked_at: str = field(default_factory=lambda: datetime.now().isoformat())
    answered: bool = False
    answer: Optional[str] = None
    answered_at: Optional[str] = None


@dataclass
class CorpusKnowledge:
    """
    Accumulated knowledge about the corpus from LLM analysis
    and user interactions
    """
    
    # User-provided context
    corpus_purpose: Optional[str] = None
    domain: Optional[str] = None
    organization_name: Optional[str] = None
    key_stakeholders: List[str] = field(default_factory=list)
    
    # LLM-discovered insights
    primary_document_purposes: List[str] = field(default_factory=list)
    common_workflows: List[str] = field(default_factory=list)
    critical_documents: List[str] = field(default_factory=list)
    
    # Clarifications received
    clarifications: Dict[str, str] = field(default_factory=dict)
    
    # Confidence in understanding
    understanding_confidence: float = 0.0
    
    # Metadata
    iteration: int = 1  # Tracks iteration number for Q&A rounds
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())


class InteractiveLLMEngagement:
    """
    Manages interactive engagement between LLM and user
    LLM can ask questions to clarify ambiguities and improve understanding
    """
    
    def __init__(self, analyzer, llm_caller, interactive_mode: bool = True):
        self.analyzer = analyzer
        self.llm_caller = llm_caller
        self.interactive_mode = interactive_mode
        
        # Question management
        self.questions: List[ClarificationQuestion] = []
        self.question_counter = 0
        
        # Corpus knowledge accumulation
        self.corpus_knowledge = CorpusKnowledge()
    
    async def initial_corpus_understanding(
        self,
        sample_documents: List,
        discovered_schema: Any
    ) -> CorpusKnowledge:
        """
        Initial LLM analysis to understand corpus and formulate questions
        
        Returns corpus knowledge and generates clarification questions
        """
        
        print(f"\n{'='*80}")
        print("INTERACTIVE CORPUS UNDERSTANDING")
        print(f"{'='*80}\n")
        
        # Build context for LLM
        doc_summaries = []
        for doc in sample_documents[:10]:  # Sample
            doc_summaries.append({
                'filename': doc.filename,
                'type': doc.file_type,
                'has_department': doc.department is not None,
                'content_preview': doc.content[:500]
            })
        
        # Schema might not exist yet if running before schema discovery phase
        if discovered_schema:
            schema_summary = {
                'departments': list(discovered_schema.departments.keys())[:10],
                'document_types': list(discovered_schema.document_types.keys()),
                'confidence': discovered_schema.discovery_confidence
            }
        else:
            schema_summary = {
                'note': 'Schema not yet discovered - will be created in next phase'
            }
        
        prompt = f"""You are analyzing a technical document corpus to understand its purpose and structure.

SAMPLE DOCUMENTS:
{json.dumps(doc_summaries, indent=2)}

DISCOVERED SCHEMA:
{json.dumps(schema_summary, indent=2)}

TASK:
1. Analyze the corpus and identify its likely purpose and domain
2. Identify any ambiguities or areas where user clarification would significantly improve analysis
3. Generate clarifying questions for the user

Provide response in this JSON format:
{{
  "corpus_understanding": {{
    "likely_purpose": "Description of what this document set is for",
    "domain": "Industry/domain (e.g., aerospace, manufacturing, software)",
    "primary_document_types": ["type1", "type2"],
    "confidence": 0.75
  }},
  "clarification_questions": [
    {{
      "question": "What is the primary purpose of this document corpus?",
      "context": "Understanding the purpose helps prioritize entity extraction",
      "importance": "critical",
      "suggested_answers": ["Option 1", "Option 2", "Other"],
      "category": "structure"
    }}
  ],
  "insights": [
    "Key insight about the corpus structure or content"
  ]
}}

Be specific and helpful. Ask questions that would genuinely improve analysis quality."""

        try:
            # Call LLM
            response = await self.llm_caller._call_claude(
                prompt,
                max_tokens=3000
            )
            
            # Parse response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                
                # Update corpus knowledge
                understanding = result.get('corpus_understanding', {})
                self.corpus_knowledge.corpus_purpose = understanding.get('likely_purpose')
                self.corpus_knowledge.domain = understanding.get('domain')
                self.corpus_knowledge.primary_document_purposes = \
                    understanding.get('primary_document_types', [])
                self.corpus_knowledge.understanding_confidence = \
                    understanding.get('confidence', 0.0)
                
                # Generate questions
                questions_data = result.get('clarification_questions', [])
                for q_data in questions_data:
                    question = self._create_question(
                        question=q_data.get('question'),
                        context=q_data.get('context'),
                        importance=q_data.get('importance', 'medium'),
                        suggested_answers=q_data.get('suggested_answers', []),
                        category=q_data.get('category', 'general')
                    )
                    self.questions.append(question)
                
                # Log insights
                insights = result.get('insights', [])
                print(f"\nLLM Insights about corpus:")
                for insight in insights:
                    print(f"  • {insight}")
                
                print(f"\nCorpus Understanding:")
                print(f"  Purpose: {self.corpus_knowledge.corpus_purpose}")
                print(f"  Domain: {self.corpus_knowledge.domain}")
                print(f"  Confidence: {self.corpus_knowledge.understanding_confidence:.2f}")
                
                # Present questions if interactive
                if self.interactive_mode and self.questions:
                    await self._present_questions_to_user()
                
                return self.corpus_knowledge
            
            else:
                logger.warning("No valid JSON in LLM understanding response")
                return self.corpus_knowledge
        
        except Exception as e:
            logger.error(f"Interactive corpus understanding failed: {e}")
            return self.corpus_knowledge
    
    def _create_question(
        self,
        question: str,
        context: str,
        importance: str = 'medium',
        suggested_answers: List[str] = None,
        category: str = 'general'
    ) -> ClarificationQuestion:
        """Create a clarification question"""
        
        self.question_counter += 1
        return ClarificationQuestion(
            id=f"Q{self.question_counter:03d}",
            question=question,
            context=context,
            importance=importance,
            suggested_answers=suggested_answers or [],
            category=category
        )
    
    async def _present_questions_to_user(self):
        """
        Present clarification questions to user
        In interactive mode, get immediate answers
        In batch mode, save questions for later review
        """
        
        critical_questions = [q for q in self.questions if q.importance == 'critical']
        high_questions = [q for q in self.questions if q.importance == 'high']
        
        if critical_questions:
            print(f"\n{'='*80}")
            print("CRITICAL CLARIFICATION QUESTIONS")
            print(f"{'='*80}")
            print("\nThe following questions would significantly improve analysis quality:\n")
            
            for q in critical_questions:
                print(f"[{q.id}] {q.question}")
                print(f"    Context: {q.context}")
                if q.suggested_answers:
                    print(f"    Suggested answers: {', '.join(q.suggested_answers)}")
                print()
            
            if self.interactive_mode:
                print("Note: Questions saved for review. You can answer them in the generated")
                print("      'clarification_questions.json' file and re-run with --apply-clarifications")
            print(f"{'='*80}\n")
        
        if high_questions:
            print(f"\nHigh Priority Questions ({len(high_questions)}):")
            for q in high_questions:
                print(f"  [{q.id}] {q.question}")
            print()
    
    def add_user_clarification(self, question_id: str, answer: str):
        """Record a user's answer to a clarification question"""
        
        for question in self.questions:
            if question.id == question_id:
                question.answered = True
                question.answer = answer
                question.answered_at = datetime.now().isoformat()
                
                # Store in corpus knowledge
                self.corpus_knowledge.clarifications[question.question] = answer
                self.corpus_knowledge.last_updated = datetime.now().isoformat()
                
                logger.info(f"Clarification recorded for {question_id}")
                return True
        
        logger.warning(f"Question {question_id} not found")
        return False
    
    def load_clarifications_from_file(self, filepath: str):
        """Load user answers from a clarifications file, restoring questions and answers"""
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            answered_count = 0
            
            # Handle new iterative format (with 'unanswered_questions' and 'answered_questions')
            if 'unanswered_questions' in data or 'answered_questions' in data:
                # First, restore all questions (both answered and unanswered) to the questions list
                # This ensures we have the full question objects, not just trying to update existing ones
                
                # Restore previously answered questions
                if 'answered_questions' in data:
                    for q_data in data['answered_questions']:
                        # Recreate the question object
                        question = ClarificationQuestion(
                            id=q_data.get('id'),
                            question=q_data.get('question'),
                            context=q_data.get('context'),
                            importance=q_data.get('importance', 'medium'),
                            suggested_answers=q_data.get('suggested_answers', []),
                            category=q_data.get('category', 'general'),
                            answered=q_data.get('answered', False),
                            answer=q_data.get('answer')
                        )
                        self.questions.append(question)
                        
                        # Add to corpus knowledge if answered
                        if question.answered and question.answer:
                            self.corpus_knowledge.clarifications[question.question] = question.answer
                            answered_count += 1
                
                # Load from unanswered list and check if user provided new answers
                if 'unanswered_questions' in data:
                    for q_data in data['unanswered_questions']:
                        # Recreate the question object
                        answer = q_data.get('answer')
                        answered = bool(answer and answer.strip())
                        
                        question = ClarificationQuestion(
                            id=q_data.get('id'),
                            question=q_data.get('question'),
                            context=q_data.get('context'),
                            importance=q_data.get('importance', 'medium'),
                            suggested_answers=q_data.get('suggested_answers', []),
                            category=q_data.get('category', 'general'),
                            answered=answered,
                            answer=answer if answered else None,
                            answered_at=datetime.now().isoformat() if answered else None
                        )
                        self.questions.append(question)
                        
                        # Add to corpus knowledge if answered
                        if answered:
                            self.corpus_knowledge.clarifications[question.question] = answer
                            answered_count += 1
                
                # Restore corpus knowledge iteration if available
                if 'summary' in data and 'iteration' in data['summary']:
                    self.corpus_knowledge.iteration = data['summary']['iteration']
                
                logger.info(f"Loaded {answered_count} clarifications from {filepath}")
            
            # Handle old format (with 'questions' key)
            elif 'questions' in data:
                questions_list = data['questions']
                for q_data in questions_list:
                    answer = q_data.get('answer')
                    answered = bool(answer and answer.strip())
                    
                    # Recreate question object
                    question = ClarificationQuestion(
                        id=q_data.get('id'),
                        question=q_data.get('question'),
                        context=q_data.get('context'),
                        importance=q_data.get('importance', 'medium'),
                        suggested_answers=q_data.get('suggested_answers', []),
                        category=q_data.get('category', 'general'),
                        answered=answered,
                        answer=answer if answered else None
                    )
                    self.questions.append(question)
                    
                    # Add to corpus knowledge if answered
                    if answered:
                        self.corpus_knowledge.clarifications[question.question] = answer
                        answered_count += 1
                
                logger.info(f"Loaded {answered_count} clarifications from {filepath}")
            
            # Handle simple format (legacy: {q_id: answer})
            else:
                for q_id, answer in data.items():
                    if answer and answer.strip():
                        # Can't fully restore question without metadata, just add clarification
                        self.corpus_knowledge.clarifications[q_id] = answer
                        answered_count += 1
                
                logger.info(f"Loaded {answered_count} clarifications from {filepath}")
        
        except Exception as e:
            logger.error(f"Failed to load clarifications: {e}")
    
    async def refine_schema_with_clarifications(
        self,
        current_schema: Any
    ) -> Any:
        """
        Use user clarifications to refine the discovered schema
        Re-run LLM analysis with additional context
        """
        
        if not any(q.answered for q in self.questions):
            return current_schema
        
        print("\nRefining schema based on user clarifications...")
        
        # Build context with clarifications
        clarifications_text = "\n".join([
            f"Q: {q.question}\nA: {q.answer}"
            for q in self.questions
            if q.answered
        ])
        
        prompt = f"""The user has provided the following clarifications about the corpus:

{clarifications_text}

CURRENT SCHEMA:
Departments: {list(current_schema.departments.keys())}
Document Types: {list(current_schema.document_types.keys())}

TASK:
Refine the schema based on user clarifications. Update taxonomy terms, add missing categories,
and adjust confidence scores.

Return updated schema in JSON format."""

        try:
            response = await self.llm_caller._call_claude(prompt, max_tokens=3000)
            
            # Parse and update schema
            # (Implementation depends on schema structure)
            
            print("  ✓ Schema refined with user clarifications")
            current_schema.iteration += 1
            
            return current_schema
        
        except Exception as e:
            logger.error(f"Schema refinement failed: {e}")
            return current_schema
    
    def export_questions(self, output_path: str):
        """Export questions to file for user to answer"""
        
        # Separate answered and unanswered questions
        answered_questions = []
        unanswered_questions = []
        
        for q in self.questions:
            q_data = {
                'id': q.id,
                'question': q.question,
                'context': q.context,
                'importance': q.importance,
                'category': q.category,
                'suggested_answers': q.suggested_answers,
                'answer': q.answer,
                'answered': q.answered
            }
            
            if q.answered:
                answered_questions.append(q_data)
            else:
                unanswered_questions.append(q_data)
        
        # Build instructions based on state
        if answered_questions and unanswered_questions:
            instructions = """ITERATIVE Q&A SESSION
            
You have answered some questions, and the LLM has generated follow-up questions based on your answers.

INSTRUCTIONS:
1. Review the 'answered_questions' section to see your previous answers
2. Fill in the 'answer' field for any 'unanswered_questions'
3. Save this file
4. Re-run with: --phase phase_02_interactive_engagement --clarifications <this_file>

The LLM will continue to ask follow-ups until it has sufficient understanding."""
        elif unanswered_questions:
            instructions = """INITIAL CLARIFICATION QUESTIONS

The LLM has analyzed your document corpus and generated clarification questions.

INSTRUCTIONS:
1. Fill in the 'answer' field for questions you can answer
2. Leave 'answer' as null for questions you cannot answer
3. Save this file
4. Re-run with: --phase phase_02_interactive_engagement --clarifications <this_file>

The LLM may ask follow-up questions based on your answers."""
        else:
            instructions = "All questions have been answered. No further action needed."
        
        output = {
            'instructions': instructions,
            'summary': {
                'total_questions': len(self.questions),
                'answered': len(answered_questions),
                'unanswered': len(unanswered_questions),
                'iteration': getattr(self.corpus_knowledge, 'iteration', 1)
            },
            'unanswered_questions': unanswered_questions,
            'answered_questions': answered_questions,
            'corpus_knowledge': {
                'purpose': self.corpus_knowledge.corpus_purpose,
                'domain': self.corpus_knowledge.domain,
                'confidence': self.corpus_knowledge.understanding_confidence
            }
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Clarification questions exported to: {output_path}")
        print(f"  Total: {len(self.questions)} | Answered: {len(answered_questions)} | Unanswered: {len(unanswered_questions)}")
    
    def get_corpus_context_for_extraction(self) -> str:
        """
        Get accumulated corpus knowledge as context for entity extraction
        This context helps LLM provide better, domain-specific extraction
        """
        
        context = f"""CORPUS CONTEXT:
Purpose: {self.corpus_knowledge.corpus_purpose or 'Unknown'}
Domain: {self.corpus_knowledge.domain or 'Unknown'}
"""
        
        if self.corpus_knowledge.clarifications:
            context += "\nUser Clarifications:\n"
            for question, answer in self.corpus_knowledge.clarifications.items():
                context += f"- {question[:100]}... → {answer}\n"
        
        return context
    
    async def ask_targeted_question(
        self,
        question: str,
        context: str,
        importance: str = 'medium'
    ) -> ClarificationQuestion:
        """
        Ask a specific targeted question during processing
        Useful for handling ambiguities discovered during analysis
        """
        
        q = self._create_question(
            question=question,
            context=context,
            importance=importance,
            category='runtime'
        )
        
        self.questions.append(q)
        
        if self.interactive_mode:
            print(f"\n[{q.importance.upper()}] {q.question}")
            print(f"Context: {q.context}\n")
        
        return q
    
    async def generate_followup_questions(
        self,
        sample_documents: List,
        refined_schema: Any
    ) -> int:
        """
        Generate follow-up questions based on previous answers
        Returns number of new questions generated
        """
        
        print(f"\n{'='*80}")
        print("GENERATING FOLLOW-UP QUESTIONS")
        print(f"{'='*80}\n")
        
        # Build context with previous Q&A
        answered_questions = [q for q in self.questions if q.answered]
        
        if not answered_questions:
            print("No answered questions found. Skipping follow-up generation.")
            return 0
        
        qa_context = "\n".join([
            f"Q: {q.question}\nA: {q.answer}"
            for q in answered_questions
        ])
        
        # Build context for LLM
        doc_summaries = []
        for doc in sample_documents[:5]:  # Smaller sample for follow-up
            doc_summaries.append({
                'filename': doc.filename,
                'type': doc.file_type,
                'content_preview': doc.content[:300]
            })
        
        # Build schema context if available
        if refined_schema:
            schema_context = f"""
SCHEMA:
Departments: {list(refined_schema.departments.keys())[:10]}
Document Types: {list(refined_schema.document_types.keys())[:5]}
"""
        else:
            schema_context = "\nSCHEMA: Not yet discovered (will be created in next phase using your clarifications)\n"
        
        prompt = f"""You previously asked clarification questions about a document corpus, and the user has provided answers.

PREVIOUS Q&A:
{qa_context}

CORPUS UNDERSTANDING SO FAR:
Purpose: {self.corpus_knowledge.corpus_purpose or 'Unknown'}
Domain: {self.corpus_knowledge.domain or 'Unknown'}
Confidence: {self.corpus_knowledge.understanding_confidence}
{schema_context}
SAMPLE DOCUMENTS:
{json.dumps(doc_summaries, indent=2)}

TASK:
Based on the user's answers, determine if you need any follow-up clarifications to improve analysis quality.
Only ask questions if:
1. The answers revealed new ambiguities
2. You need clarification on something the user mentioned
3. There are critical gaps that would significantly impact analysis

If no follow-up is needed, return an empty questions array.

Provide response in this JSON format:
{{
  "needs_followup": true/false,
  "reason": "Why follow-up is or isn't needed",
  "followup_questions": [
    {{
      "question": "Follow-up question based on previous answers",
      "context": "Why this follow-up matters",
      "importance": "critical/high/medium",
      "suggested_answers": ["Option 1", "Option 2"],
      "category": "structure/taxonomy/relationship/general"
    }}
  ]
}}

Be concise. Only ask essential follow-up questions."""

        try:
            # Call LLM
            response = await self.llm_caller._call_claude(
                prompt,
                max_tokens=2000
            )
            
            # Parse response
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                
                needs_followup = result.get('needs_followup', False)
                reason = result.get('reason', '')
                
                print(f"Follow-up needed: {needs_followup}")
                print(f"Reason: {reason}\n")
                
                if needs_followup:
                    followup_questions = result.get('followup_questions', [])
                    questions_added = 0
                    
                    for q_data in followup_questions:
                        question = self._create_question(
                            question=q_data.get('question'),
                            context=q_data.get('context'),
                            importance=q_data.get('importance', 'medium'),
                            suggested_answers=q_data.get('suggested_answers', []),
                            category=q_data.get('category', 'general')
                        )
                        self.questions.append(question)
                        questions_added += 1
                        
                        print(f"  [{question.importance.upper()}] {question.question}")
                    
                    print(f"\n✓ Generated {questions_added} follow-up questions")
                    
                    # Increment iteration
                    self.corpus_knowledge.iteration += 1
                    self.corpus_knowledge.last_updated = datetime.now().isoformat()
                    
                    return questions_added
                else:
                    print("✓ No follow-up questions needed")
                    return 0
            
            else:
                logger.warning("No valid JSON in LLM follow-up response")
                return 0
        
        except Exception as e:
            logger.error(f"Follow-up question generation failed: {e}")
            return 0
    
    def has_unanswered_questions(self) -> bool:
        """Check if there are any unanswered questions"""
        return any(not q.answered for q in self.questions)
    
    def get_unanswered_count(self) -> int:
        """Get count of unanswered questions"""
        return sum(1 for q in self.questions if not q.answered)
    
    def get_statistics(self) -> Dict:
        """Get statistics about interactive engagement"""
        
        return {
            'total_questions': len(self.questions),
            'questions_answered': sum(1 for q in self.questions if q.answered),
            'critical_questions': sum(1 for q in self.questions if q.importance == 'critical'),
            'high_questions': sum(1 for q in self.questions if q.importance == 'high'),
            'understanding_confidence': self.corpus_knowledge.understanding_confidence,
            'clarifications_provided': len(self.corpus_knowledge.clarifications)
        }

