"""
Narrative Manager
Manages evolving purpose and structural narratives
"""

from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class NarrativeManager:
    """Manages evolving purpose and structural narratives"""
    
    def __init__(self, llm_caller: Any):
        """
        Initialize narrative manager.
        
        Args:
            llm_caller: LLM service for narrative refinement
        """
        self.llm_caller = llm_caller
        self.purpose_narrative = ""
        self.structural_narrative = ""
        logger.info("Narrative manager initialized")
    
    async def update_narratives(self, new_answer: str, question: str, iteration: int, 
                               current_purpose: str = "", current_structural: str = "") -> Dict[str, str]:
        """
        Refine narratives with new information.
        
        Args:
            new_answer: New answer to incorporate
            question: Question that was answered
            iteration: Current iteration number
            current_purpose: Current purpose narrative
            current_structural: Current structural narrative
            
        Returns:
            Dictionary with 'purpose' and 'structural' narratives
        """
        target_length = self.calculate_target_length(iteration)
        
        prompt = f"""You are building understanding of a document corpus through Q&A.

Current Purpose Narrative: {current_purpose or '[Not yet established]'}
Current Structural Narrative: {current_structural or '[Not yet established]'}

New Q&A:
Q: {question}
A: {new_answer}

Refine BOTH narratives to incorporate this information.
Target length: {target_length}

Requirements:
- Keep narratives clear, specific, and grounded in the answers
- Purpose narrative: What the corpus is used for, why it exists
- Structural narrative: How documents are organized, what types exist, organizational context
- Build upon previous narratives, don't replace entirely unless contradicted
- Use concrete details from the answer

Format: Return ONLY a JSON object with "purpose" and "structural" keys.
Example: {{"purpose": "...", "structural": "..."}}
"""
        
        try:
            response = await self.llm_caller.call_llm(prompt, max_tokens=500, temperature=0.6)
            
            import json
            refined = json.loads(response)
            
            self.purpose_narrative = refined.get('purpose', current_purpose)
            self.structural_narrative = refined.get('structural', current_structural)
            
            logger.info(f"Narratives updated (iteration {iteration})")
            return {
                'purpose': self.purpose_narrative,
                'structural': self.structural_narrative
            }
            
        except Exception as e:
            logger.error(f"Failed to update narratives: {e}")
            # Fallback: simple concatenation
            return self._fallback_update(new_answer, question, current_purpose, current_structural)
    
    def calculate_target_length(self, iteration: int) -> str:
        """
        Adaptive length strategy.
        
        Args:
            iteration: Current iteration number
            
        Returns:
            Target length description
        """
        if iteration <= 2:
            return "2 sentences (~50 words)"
        elif iteration <= 5:
            return "3-4 sentences (~100 words)"
        else:
            return "5-6 sentences (~150 words)"
    
    def should_expand_narrative(self, new_answer: str) -> bool:
        """
        Decide if expansion is warranted.
        
        Args:
            new_answer: New answer to evaluate
            
        Returns:
            True if narrative should expand
        """
        # Check if new answer introduces new concepts
        if any(keyword in new_answer.lower() for keyword in ['new', 'also', 'additionally', 'furthermore']):
            return True
        
        # Check if answer is substantial
        if len(new_answer.split()) > 30:
            return True
        
        return False
    
    def _fallback_update(self, new_answer: str, question: str, 
                        current_purpose: str, current_structural: str) -> Dict[str, str]:
        """Fallback narrative update without LLM"""
        # Simple heuristic-based update
        new_purpose = current_purpose
        new_structural = current_structural
        
        # Update purpose if question mentions purpose
        if 'purpose' in question.lower() or 'used for' in question.lower():
            new_purpose = f"{current_purpose} {new_answer[:100]}" if current_purpose else new_answer[:100]
        
        # Update structural if question mentions structure/organization
        if any(keyword in question.lower() for keyword in ['structure', 'organize', 'types', 'departments']):
            new_structural = f"{current_structural} {new_answer[:100]}" if current_structural else new_answer[:100]
        
        return {
            'purpose': new_purpose.strip(),
            'structural': new_structural.strip()
        }

