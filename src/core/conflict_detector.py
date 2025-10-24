"""
Comprehensive Conflict Detection Service
Implements rule-based, pattern-based, and LLM-based conflict detection
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass
import re
import json
import logging
from collections import defaultdict
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

# Stopwords to filter out from pattern matching (common words that create false positives)
STOPWORDS = {
    'be', 'is', 'are', 'was', 'were', 'been', 'being',
    'have', 'has', 'had', 'having',
    'do', 'does', 'did', 'done', 'doing',
    'use', 'uses', 'used', 'using',
    'make', 'makes', 'made', 'making',
    'get', 'gets', 'got', 'gotten', 'getting',
    'take', 'takes', 'took', 'taken', 'taking',
    'go', 'goes', 'went', 'gone', 'going',
    'come', 'comes', 'came', 'coming',
    'see', 'sees', 'saw', 'seen', 'seeing',
    'know', 'knows', 'knew', 'known', 'knowing',
    'give', 'gives', 'gave', 'given', 'giving',
    'find', 'finds', 'found', 'finding',
    'tell', 'tells', 'told', 'telling',
    'call', 'calls', 'called', 'calling',
    'try', 'tries', 'tried', 'trying',
    'keep', 'keeps', 'kept', 'keeping'
}


@dataclass
class Conflict:
    """Represents a detected conflict between documents"""
    type: str  # 'contradiction', 'inconsistency', 'missing_reference', etc.
    severity: str  # 'high', 'medium', 'low'
    doc1_id: str
    doc2_id: str
    description: str
    evidence: List[str]
    suggested_resolution: str = ""
    confidence: float = 0.85
    detected_by: str = "rule_based"  # 'rule_based', 'pattern_based', 'llm_based'


class ConflictDetectionService:
    """
    Comprehensive conflict detection across multiple strategies
    
    Strategies:
    1. Rule-based: Deterministic conflicts (missing refs, data inconsistencies)
    2. Pattern-based: Regex patterns for contradictory statements
    3. LLM-based: Semantic contradiction detection (batched for efficiency)
    """
    
    def __init__(self, analyzer, llm_caller=None):
        self.analyzer = analyzer
        self.llm_caller = llm_caller
        self.conflicts: List[Conflict] = []
    
    async def detect_all_conflicts(self, metrics=None) -> List[Conflict]:
        """Run all conflict detection strategies"""
        
        print(f"\n{'='*80}")
        print("CONFLICT DETECTION")
        print(f"{'='*80}\n")
        
        conflicts = []
        
        # 1. Rule-based conflicts (fast, deterministic)
        print("Running rule-based conflict detection...")
        rule_conflicts = await self.detect_rule_based_conflicts()
        conflicts.extend(rule_conflicts)
        print(f"  ✓ Found {len(rule_conflicts)} rule-based conflicts")
        
        # 2. Pattern-based conflicts (fast, high precision)
        print("\nRunning pattern-based conflict detection...")
        pattern_conflicts = await self.detect_pattern_conflicts()
        conflicts.extend(pattern_conflicts)
        print(f"  ✓ Found {len(pattern_conflicts)} pattern-based conflicts")
        
        # 3. LLM-based conflicts (slower, high recall) - batched
        if self.llm_caller:
            print("\nRunning LLM-based conflict detection (batched)...")
            llm_conflicts = await self.detect_llm_conflicts()
            conflicts.extend(llm_conflicts)
            print(f"  ✓ Found {len(llm_conflicts)} LLM-detected conflicts")
        
        # Deduplicate and rank
        print("\nDeduplicating and ranking conflicts...")
        conflicts = self.deduplicate_and_rank(conflicts)
        print(f"  ✓ Total unique conflicts before validation: {len(conflicts)}")
        
        # 4. LLM validation and filtering (removes false positives)
        if self.llm_caller:
            print("\nValidating conflicts with LLM (filtering false positives)...")
            conflicts = await self.validate_conflicts_with_llm(conflicts)
            print(f"  ✓ Verified conflicts after LLM validation: {len(conflicts)}")
        
        self.conflicts = conflicts
        
        # Update metrics
        if metrics:
            for conflict in conflicts:
                metrics.log_conflict(conflict.type, conflict.severity)
        
        print(f"\n{'='*80}")
        print(f"CONFLICT DETECTION COMPLETE: {len(conflicts)} conflicts found")
        print(f"{'='*80}\n")
        
        return conflicts
    
    async def detect_rule_based_conflicts(self) -> List[Conflict]:
        """
        Rule-based deterministic conflict detection
        - Missing references
        - Data inconsistencies
        - Duplicate entities with different values
        """
        
        conflicts = []
        
        # 1. Missing document references
        conflicts.extend(await self.detect_missing_references())
        
        # 2. Data inconsistencies (same entity, different values)
        conflicts.extend(await self.detect_data_inconsistencies())
        
        # 3. Duplicate document IDs
        conflicts.extend(await self.detect_duplicate_documents())
        
        # 4. Broken cross-references
        conflicts.extend(await self.detect_broken_cross_references())
        
        return conflicts
    
    async def detect_missing_references(self) -> List[Conflict]:
        """Find references to documents that don't exist"""
        
        conflicts = []
        doc_ids = set(self.analyzer.documents.keys())
        doc_filenames = set(doc.filename for doc in self.analyzer.documents.values())
        
        for doc_id, doc in self.analyzer.documents.items():
            # Check explicit references list
            for ref in doc.references:
                if ref not in doc_ids and ref not in doc_filenames:
                    conflicts.append(Conflict(
                        type='missing_reference',
                        severity='high',
                        doc1_id=doc_id,
                        doc2_id=ref,
                        description=f'{doc.filename} references missing document {ref}',
                        evidence=[f'Reference found in {doc.filename}'],
                        suggested_resolution=f'Locate document {ref} or remove reference',
                        confidence=0.95,
                        detected_by='rule_based'
                    ))
        
        return conflicts
    
    async def detect_data_inconsistencies(self) -> List[Conflict]:
        """
        Detect same parameter with different values across documents
        
        Example: Document A says "max temp: 80°C", Document B says "max temp: 90°C"
        """
        
        conflicts = []
        
        # Track numeric values with their contexts
        value_contexts = defaultdict(lambda: defaultdict(list))
        
        # Patterns to capture "parameter: value" or "parameter is value" pairs
        value_patterns = [
            r'(\w+(?:\s+\w+){0,3})\s*:\s*([0-9.]+\s*[A-Za-z°%]*)',  # "Temperature: 80°C"
            r'(\w+(?:\s+\w+){0,3})\s+(?:is|are|=|equals?)\s+([0-9.]+\s*[A-Za-z°%]*)',  # "Temperature is 80"
            r'(\w+(?:\s+\w+){0,3})\s+(?:shall|must)\s+(?:be|equal)\s+([0-9.]+\s*[A-Za-z°%]*)',  # "Temperature shall be 80"
        ]
        
        for doc_id, doc in self.analyzer.documents.items():
            content = doc.content[:10000]  # First 10K characters
            
            for pattern in value_patterns:
                for match in re.finditer(pattern, content, re.IGNORECASE):
                    parameter = match.group(1).strip().lower()
                    value = match.group(2).strip()
                    
                    # Normalize parameter name (remove extra spaces)
                    param_normalized = re.sub(r'\s+', ' ', parameter)
                    
                    # Skip very generic parameters (too many false positives)
                    generic_params = {'value', 'number', 'amount', 'size', 'item', 'page', 'section', 'version'}
                    if param_normalized in generic_params:
                        continue
                    
                    # Skip if parameter is too short (likely not meaningful)
                    if len(param_normalized) < 3:
                        continue
                    
                    value_contexts[param_normalized][value].append({
                        'doc_id': doc_id,
                        'doc_name': doc.filename,
                        'context': match.group(0)
                    })
        
        # Find conflicting values for same parameter
        for parameter, values_dict in value_contexts.items():
            if len(values_dict) <= 1:
                continue  # No conflict if only one value exists
            
            # Check if parameter appears in multiple documents
            all_docs = set()
            for contexts_list in values_dict.values():
                all_docs.update(c['doc_id'] for c in contexts_list)
            
            if len(all_docs) <= 1:
                continue  # No conflict if only in one document
            
            # Create conflicts for pairs of different values
            values_list = list(values_dict.keys())
            
            # Only report first pair to avoid explosion of conflicts
            docs_with_v1 = values_dict[values_list[0]]
            docs_with_v2 = values_dict[values_list[1]]
            
            conflicts.append(Conflict(
                type='data_inconsistency',
                severity='medium',
                doc1_id=docs_with_v1[0]['doc_id'],
                doc2_id=docs_with_v2[0]['doc_id'],
                description=f'Inconsistent values for "{parameter}": {values_list[0]} vs {values_list[1]}',
                evidence=[
                    f'{docs_with_v1[0]["doc_name"]}: {docs_with_v1[0]["context"]}',
                    f'{docs_with_v2[0]["doc_name"]}: {docs_with_v2[0]["context"]}'
                ],
                suggested_resolution=f'Verify correct value for "{parameter}" with subject matter experts and standardize across documents',
                confidence=0.70,
                detected_by='rule_based'
            ))
        
        return conflicts
    
    async def detect_duplicate_documents(self) -> List[Conflict]:
        """Detect potential duplicate or conflicting document versions"""
        
        conflicts = []
        
        # Group by similar filenames (ignoring revision suffixes)
        filename_groups = defaultdict(list)
        
        for doc_id, doc in self.analyzer.documents.items():
            # Strip common version indicators
            base_name = re.sub(r'[-_](v\d+|rev[a-z0-9]|[a-z])\.(docx|pdf|xlsx)$', 
                             '', doc.filename, flags=re.IGNORECASE)
            filename_groups[base_name].append((doc_id, doc))
        
        # Check for potential duplicates
        for base_name, doc_list in filename_groups.items():
            if len(doc_list) > 1:
                # Potential version conflict
                for i, (doc1_id, doc1) in enumerate(doc_list):
                    for doc2_id, doc2 in doc_list[i+1:]:
                        conflicts.append(Conflict(
                            type='potential_duplicate',
                            severity='medium',
                            doc1_id=doc1_id,
                            doc2_id=doc2_id,
                            description=f'Potential duplicate or version conflict: {doc1.filename} vs {doc2.filename}',
                            evidence=[f'Similar filenames: {doc1.filename}, {doc2.filename}'],
                            suggested_resolution='Review documents to determine if one supersedes the other',
                            confidence=0.70,
                            detected_by='rule_based'
                        ))
        
        return conflicts
    
    async def detect_broken_cross_references(self) -> List[Conflict]:
        """Detect cross-references in content that point to non-existent documents"""
        
        conflicts = []
        
        # Extract all document IDs from filenames
        known_doc_ids = set()
        for doc in self.analyzer.documents.values():
            # Extract doc ID from filename (e.g., WI-A-1234 from WI-A-1234-PC.docx)
            match = re.search(r'\b([A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?)\b', doc.filename)
            if match:
                known_doc_ids.add(match.group(1))
        
        # Check content for references to doc IDs
        id_pattern = r'\b([A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?)\b'
        
        for doc_id, doc in self.analyzer.documents.items():
            # Find all doc ID references in content
            refs_found = re.findall(id_pattern, doc.content[:10000])  # First 10K chars
            
            for ref in set(refs_found):
                # Skip if it's the document's own ID
                if ref.upper() in doc.filename.upper():
                    continue
                
                # Check if referenced doc exists
                if ref not in known_doc_ids:
                    conflicts.append(Conflict(
                        type='broken_cross_reference',
                        severity='medium',
                        doc1_id=doc_id,
                        doc2_id=ref,
                        description=f'{doc.filename} references non-existent document {ref}',
                        evidence=[f'Reference "{ref}" found in content'],
                        suggested_resolution=f'Verify document {ref} exists or update reference',
                        confidence=0.80,
                        detected_by='rule_based'
                    ))
        
        return conflicts
    
    async def detect_pattern_conflicts(self) -> List[Conflict]:
        """
        Pattern-based conflict detection using regex
        Finds contradictory requirement statements
        """
        
        conflicts = []
        filtered_count = 0  # Track how many false positives we filter out
        
        # Requirement contradiction patterns (improved to capture phrases, not just single words)
        requirement_patterns = [
            # SHALL vs SHALL NOT - capture up to 4 words (phrase-based)
            (r'SHALL\s+NOT\s+(\w+(?:\s+\w+){0,3})', r'SHALL\s+(?!NOT\s)(\w+(?:\s+\w+){0,3})', 'contradictory_requirement'),
            # MUST vs MUST NOT - capture up to 4 words (phrase-based)
            (r'MUST\s+NOT\s+(?:BE\s+)?(\w+(?:\s+\w+){0,3})', r'MUST\s+(?!NOT\s)(?:BE\s+)?(\w+(?:\s+\w+){0,3})', 'contradictory_requirement'),
            # REMOVED: Version mismatch pattern - it used same regex twice and caused massive false positives
        ]
        
        doc_list = list(self.analyzer.documents.items())
        
        # Compare document pairs
        for i, (doc1_id, doc1) in enumerate(doc_list):
            for doc2_id, doc2 in doc_list[i+1:]:
                
                # Skip if documents are not related (different departments, etc.)
                if doc1.department and doc2.department and doc1.department != doc2.department:
                    continue
                
                # Check for contradictory patterns
                for positive_pattern, negative_pattern, conflict_type in requirement_patterns:
                    # Find positive matches in doc1 and doc2
                    positive_matches_doc1 = set(
                        m.lower() if isinstance(m, str) else m[0].lower()
                        for m in re.findall(positive_pattern, doc1.content[:5000], re.IGNORECASE)
                    )
                    positive_matches_doc2 = set(
                        m.lower() if isinstance(m, str) else m[0].lower()
                        for m in re.findall(positive_pattern, doc2.content[:5000], re.IGNORECASE)
                    )
                    
                    # Find negative matches in doc1 and doc2
                    negative_matches_doc1 = set(
                        m.lower() if isinstance(m, str) else m[0].lower()
                        for m in re.findall(negative_pattern, doc1.content[:5000], re.IGNORECASE)
                    )
                    negative_matches_doc2 = set(
                        m.lower() if isinstance(m, str) else m[0].lower()
                        for m in re.findall(negative_pattern, doc2.content[:5000], re.IGNORECASE)
                    )
                    
                    # Find actual contradictions:
                    # - Words that are positive in doc1 but negative in doc2
                    # - Words that are negative in doc1 but positive in doc2
                    contradictions_1to2 = positive_matches_doc1 & negative_matches_doc2
                    contradictions_2to1 = negative_matches_doc1 & positive_matches_doc2
                    all_contradictions = contradictions_1to2 | contradictions_2to1
                    
                    if all_contradictions:
                        # Filter out meaningless words/phrases (stopwords, short words)
                        meaningful_contradictions = self._filter_meaningful_words(all_contradictions)
                        
                        if not meaningful_contradictions:
                            # No meaningful contradictions found, skip
                            filtered_count += len(all_contradictions)
                            continue
                        
                        # Take first meaningful contradiction
                        term = list(meaningful_contradictions)[0]
                        
                        # Extract larger context with sentence boundaries
                        context1 = self._extract_context(doc1, term, window=250)
                        context2 = self._extract_context(doc2, term, window=250)
                        
                        if not context1 or not context2 or context1 == f"...{term}..." or context2 == f"...{term}...":
                            # Context extraction failed, skip
                            continue
                        
                        # Calculate similarity with stricter threshold
                        similarity = self._text_similarity(context1, context2)
                        
                        # Stricter threshold: 0.92 (was 0.70)
                        # Only report as conflict if contexts are sufficiently different
                        if similarity < 0.92:
                            # Additional validation: check if they're actually opposite statements
                            if not self._are_contexts_meaningfully_different(context1, context2):
                                # Same direction (both positive or both negative), likely false positive
                                filtered_count += 1
                                logger.debug(
                                    f"Filtered false positive (same direction): {doc1.filename} vs {doc2.filename}"
                                )
                                continue
                            
                            # Calculate confidence based on how different contexts are
                            confidence_base = 0.75
                            confidence_bonus = (0.92 - similarity) * 0.3  # Lower similarity = higher confidence
                            final_confidence = min(0.95, confidence_base + confidence_bonus)
                            
                            conflicts.append(Conflict(
                                type=conflict_type,
                                severity='high',
                                doc1_id=doc1_id,
                                doc2_id=doc2_id,
                                description=f'Contradictory requirements for: {", ".join(list(meaningful_contradictions)[:3])}',
                                evidence=[
                                    f'{doc1.filename}: {context1}',
                                    f'{doc2.filename}: {context2}'
                                ],
                                suggested_resolution=f'Review and reconcile conflicting requirements about "{term}"',
                                confidence=final_confidence,
                                detected_by='pattern_based'
                            ))
                        else:
                            filtered_count += 1
                            logger.debug(
                                f"Filtered false positive (high similarity {similarity:.2f}): "
                                f"{doc1.filename} vs {doc2.filename}"
                            )
        
        if filtered_count > 0:
            logger.info(f"Filtered {filtered_count} false positive pattern-based conflicts (high similarity)")
        
        return conflicts
    
    def _extract_context(self, doc, term: str, window: int = 250) -> str:
        """
        Extract context around a term, preferring complete sentences
        
        Args:
            doc: Document to extract from
            term: Term to find context around
            window: Character window size (increased from 100 to 250)
            
        Returns:
            Context string around the term
        """
        content = doc.content
        content_lower = content.lower()
        term_lower = term.lower()
        
        term_pos = content_lower.find(term_lower)
        if term_pos == -1:
            return f"...{term}..."
        
        # Initial window
        start = max(0, term_pos - window)
        end = min(len(content), term_pos + len(term) + window)
        context = content[start:end]
        
        # Try to expand to sentence boundaries for better context
        sentence_markers = ['. ', '! ', '? ', '\n\n']
        
        # Find previous sentence start
        prev_sentence = -1
        for marker in sentence_markers:
            pos = context.rfind(marker, 0, window)
            if pos > prev_sentence:
                prev_sentence = pos
        
        if prev_sentence > 0:
            context = context[prev_sentence + 2:]
        
        # Find next sentence end
        next_sentence = -1
        for marker in sentence_markers:
            pos = context.find(marker, window)
            if pos > 0 and (next_sentence < 0 or pos < next_sentence):
                next_sentence = pos
        
        if next_sentence > 0:
            context = context[:next_sentence + 1]
        
        # Normalize whitespace
        context = ' '.join(context.split())
        return f"...{context}..."
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two text strings
        Returns value between 0.0 (completely different) and 1.0 (identical)
        """
        if not text1 or not text2:
            return 0.0
        
        # Normalize texts for comparison
        t1 = re.sub(r'\s+', ' ', text1.lower().strip())
        t2 = re.sub(r'\s+', ' ', text2.lower().strip())
        
        # Use SequenceMatcher for similarity
        return SequenceMatcher(None, t1, t2).ratio()
    
    def _filter_meaningful_words(self, words: Set[str]) -> Set[str]:
        """
        Filter out stopwords, short words, and meaningless terms
        
        Args:
            words: Set of words/phrases to filter
            
        Returns:
            Set of meaningful words/phrases
        """
        meaningful = set()
        
        for word in words:
            word_clean = word.strip().lower()
            
            # Skip if too short (less than 4 characters)
            if len(word_clean) < 4:
                continue
            
            # For multi-word phrases, check the key words
            words_in_phrase = word_clean.split()
            if len(words_in_phrase) == 1:
                # Single word - check if stopword
                if word_clean in STOPWORDS:
                    continue
            else:
                # Multi-word phrase - check if all words are stopwords
                if all(w in STOPWORDS for w in words_in_phrase):
                    continue
            
            # Skip if just digits
            if word_clean.replace('.', '').isdigit():
                continue
            
            # Must contain letters
            if not any(c.isalpha() for c in word_clean):
                continue
            
            meaningful.add(word)
        
        return meaningful
    
    def _are_contexts_meaningfully_different(self, context1: str, context2: str) -> bool:
        """
        Check if contexts represent genuinely different statements
        
        Args:
            context1: First context string
            context2: Second context string
            
        Returns:
            True if contexts are meaningfully different (actual conflict)
        """
        # Normalize for comparison
        norm1 = ' '.join(context1.lower().split())
        norm2 = ' '.join(context2.lower().split())
        
        # If nearly identical (>90% similar), not a real conflict
        similarity = SequenceMatcher(None, norm1, norm2).ratio()
        if similarity > 0.90:
            return False
        
        # Check for opposite meanings (positive vs negative requirements)
        positive_indicators = ['shall ', 'must ', 'required', 'will ', 'mandatory']
        negative_indicators = ['shall not', 'must not', 'prohibited', 'forbidden', 'will not', 'not allowed']
        
        has_positive_1 = any(ind in norm1 for ind in positive_indicators)
        has_negative_1 = any(ind in norm1 for ind in negative_indicators)
        has_positive_2 = any(ind in norm2 for ind in positive_indicators)
        has_negative_2 = any(ind in norm2 for ind in negative_indicators)
        
        # Real conflict: one is positive, the other is negative
        is_opposite = (has_positive_1 and has_negative_2) or (has_negative_1 and has_positive_2)
        
        # If both are positive or both are negative, they're likely saying the same thing
        if (has_positive_1 and has_positive_2 and not has_negative_1 and not has_negative_2):
            return False
        if (has_negative_1 and has_negative_2):
            return False
        
        return is_opposite
    
    async def detect_llm_conflicts(self, batch_size: int = 5) -> List[Conflict]:
        """
        LLM-based semantic conflict detection
        Batched for efficiency
        """
        
        if not self.llm_caller:
            return []
        
        conflicts = []
        
        # Select document pairs likely to have conflicts
        # (same department, related types, shared entities)
        candidate_pairs = self._identify_conflict_candidate_pairs()
        
        # Process in batches
        for i in range(0, len(candidate_pairs), batch_size):
            batch = candidate_pairs[i:i + batch_size]
            
            try:
                batch_conflicts = await self._analyze_conflict_batch_with_llm(batch)
                conflicts.extend(batch_conflicts)
            except Exception as e:
                logger.warning(f"LLM conflict batch failed: {e}")
                continue
        
        return conflicts
    
    def _identify_conflict_candidate_pairs(self, max_pairs: int = 20) -> List[tuple]:
        """
        Identify document pairs likely to have conflicts
        Focus LLM analysis on high-value pairs
        """
        
        candidates = []
        doc_list = list(self.analyzer.documents.items())
        
        # Strategy 1: Same department pairs
        dept_groups = defaultdict(list)
        for doc_id, doc in doc_list:
            if doc.department:
                dept_groups[doc.department].append((doc_id, doc))
        
        for dept, docs in dept_groups.items():
            if len(docs) >= 2:
                # Add a few pairs from same department
                for i in range(min(2, len(docs) - 1)):
                    candidates.append((docs[i], docs[i+1]))
        
        # Strategy 2: Documents with shared entities
        entity_groups = defaultdict(list)
        for doc_id, doc in doc_list:
            for entity in doc.entities:
                entity_text = entity.get('text', '').lower()
                entity_groups[entity_text].append((doc_id, doc))
        
        # Find docs sharing multiple entities
        for entity_text, docs in entity_groups.items():
            if len(docs) >= 2:
                candidates.append((docs[0], docs[1]))
        
        # Deduplicate based on document IDs and limit
        seen_pairs = set()
        unique_candidates = []
        for (doc1_id, doc1), (doc2_id, doc2) in candidates:
            # Create a canonical pair key (sorted to handle (A,B) == (B,A))
            pair_key = tuple(sorted([doc1_id, doc2_id]))
            if pair_key not in seen_pairs:
                seen_pairs.add(pair_key)
                unique_candidates.append(((doc1_id, doc1), (doc2_id, doc2)))
                if len(unique_candidates) >= max_pairs:
                    break
        
        return unique_candidates
    
    async def _analyze_conflict_batch_with_llm(
        self,
        doc_pairs: List[tuple]
    ) -> List[Conflict]:
        """Analyze batch of document pairs for conflicts using LLM"""
        
        # Build batch prompt
        pair_summaries = []
        for idx, ((doc1_id, doc1), (doc2_id, doc2)) in enumerate(doc_pairs, 1):
            pair_summaries.append({
                'pair_id': idx,
                'doc1': {
                    'id': doc1_id,
                    'filename': doc1.filename,
                    'preview': doc1.content[:1000]
                },
                'doc2': {
                    'id': doc2_id,
                    'filename': doc2.filename,
                    'preview': doc2.content[:1000]
                }
            })
        
        prompt = f"""Analyze these document pairs for potential conflicts or contradictions:

{json.dumps(pair_summaries, indent=2)}

Identify:
1. Contradictory requirements or statements
2. Inconsistent data or specifications
3. Conflicting procedures or guidelines

Return JSON array of conflicts found:
[
  {{
    "pair_id": 1,
    "conflict_type": "contradictory_requirement",
    "severity": "high",
    "description": "Brief description",
    "evidence": ["quote from doc1", "quote from doc2"]
  }}
]

Only report actual conflicts, not just differences."""

        try:
            response = await self.llm_caller._call_claude(prompt, max_tokens=2000)
            
            # Parse response
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                conflicts_data = json.loads(json_match.group())
                
                # Convert to Conflict objects
                conflicts = []
                for c_data in conflicts_data:
                    pair_id = c_data.get('pair_id', 1)
                    if pair_id <= len(doc_pairs):
                        (doc1_id, doc1), (doc2_id, doc2) = doc_pairs[pair_id - 1]
                        
                        conflict = Conflict(
                            type=c_data.get('conflict_type', 'semantic_conflict'),
                            severity=c_data.get('severity', 'medium'),
                            doc1_id=doc1_id,
                            doc2_id=doc2_id,
                            description=c_data.get('description', ''),
                            evidence=c_data.get('evidence', []),
                            suggested_resolution=c_data.get('resolution', ''),
                            confidence=0.75,  # LLM-based has moderate confidence
                            detected_by='llm_based'
                        )
                        conflicts.append(conflict)
                
                return conflicts
            
            return []
        
        except Exception as e:
            logger.error(f"LLM conflict analysis failed: {e}")
            return []
    
    def deduplicate_and_rank(self, conflicts: List[Conflict]) -> List[Conflict]:
        """
        Remove duplicate conflicts and rank by severity/confidence
        """
        
        # Deduplicate based on doc pairs and type
        seen = set()
        unique_conflicts = []
        
        for conflict in conflicts:
            # Create key for deduplication
            key = (
                min(conflict.doc1_id, conflict.doc2_id),
                max(conflict.doc1_id, conflict.doc2_id),
                conflict.type
            )
            
            if key not in seen:
                seen.add(key)
                unique_conflicts.append(conflict)
        
        # Rank by severity then confidence
        severity_order = {'high': 0, 'medium': 1, 'low': 2}
        unique_conflicts.sort(
            key=lambda c: (severity_order.get(c.severity, 3), -c.confidence)
        )
        
        return unique_conflicts
    
    async def validate_conflicts_with_llm(
        self, 
        conflicts: List[Conflict], 
        batch_size: int = 10
    ) -> List[Conflict]:
        """
        Validate detected conflicts with LLM to filter false positives
        and enhance with narrative explanations
        
        Args:
            conflicts: List of detected conflicts to validate
            batch_size: Number of conflicts to validate per LLM call
            
        Returns:
            List of validated conflicts (false positives removed, narratives added)
        """
        
        if not self.llm_caller or not conflicts:
            return conflicts
        
        validated_conflicts = []
        total_filtered = 0
        
        # Process conflicts in batches
        for i in range(0, len(conflicts), batch_size):
            batch = conflicts[i:i + batch_size]
            
            try:
                validated_batch = await self._validate_conflict_batch(batch)
                validated_conflicts.extend(validated_batch)
                filtered_count = len(batch) - len(validated_batch)
                total_filtered += filtered_count
                
                if filtered_count > 0:
                    logger.info(f"  Filtered {filtered_count} false positives from batch {i//batch_size + 1}")
            
            except Exception as e:
                logger.warning(f"Conflict validation batch {i//batch_size + 1} failed: {e}")
                # On error, keep the original conflicts (conservative approach)
                validated_conflicts.extend(batch)
                continue
        
        logger.info(f"Total false positives filtered by LLM: {total_filtered}")
        
        return validated_conflicts
    
    async def _validate_conflict_batch(self, conflicts: List[Conflict]) -> List[Conflict]:
        """
        Validate a batch of conflicts using LLM
        
        Returns only the conflicts that are determined to be real conflicts,
        with enhanced descriptions/narratives
        """
        
        # Build validation prompt
        conflict_summaries = []
        for idx, conflict in enumerate(conflicts, 1):
            doc1 = self.analyzer.documents.get(conflict.doc1_id)
            doc2 = self.analyzer.documents.get(conflict.doc2_id)
            
            conflict_summaries.append({
                'id': idx,
                'type': conflict.type,
                'severity': conflict.severity,
                'doc1': doc1.filename if doc1 else conflict.doc1_id,
                'doc2': doc2.filename if doc2 else conflict.doc2_id,
                'description': conflict.description,
                'evidence': conflict.evidence[:2]  # First 2 pieces of evidence
            })
        
        prompt = f"""You are analyzing potential conflicts detected in document analysis. Your task is to:

1. Determine if each potential conflict is a TRUE CONFLICT or a FALSE POSITIVE
2. For true conflicts, provide a clear, concise narrative explanation
3. Filter out false positives (same information, minor differences, standard boilerplate)

Conflicts to validate:
{json.dumps(conflict_summaries, indent=2)}

For each conflict, analyze the evidence carefully. Common FALSE POSITIVES include:
- Same boilerplate text appearing in multiple documents
- Same requirements stated identically
- Standard headers, footers, or disclaimers
- Minor formatting differences of the same content

Return a JSON array with ONLY the true conflicts:
[
  {{
    "id": 1,
    "is_true_conflict": true,
    "narrative": "Brief explanation of why this is a real conflict and what the contradiction is",
    "severity": "high|medium|low"
  }}
]

If a conflict is a false positive, DO NOT include it in the output array. Only return actual conflicts.
Be strict - when in doubt, it's likely a false positive."""

        try:
            response = await self.llm_caller._call_claude(prompt, max_tokens=3000)
            
            # Parse response
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if not json_match:
                logger.warning("No JSON array found in LLM validation response")
                return conflicts  # Return original on parse failure
            
            validation_results = json.loads(json_match.group())
            
            # Build list of validated conflicts
            validated = []
            for result in validation_results:
                conflict_id = result.get('id')
                if not conflict_id or conflict_id > len(conflicts):
                    continue
                
                # Get the original conflict
                original_conflict = conflicts[conflict_id - 1]
                
                # Only include if marked as true conflict
                if result.get('is_true_conflict', False):
                    # Update with LLM narrative and potentially adjusted severity
                    narrative = result.get('narrative', '')
                    if narrative:
                        original_conflict.description = narrative
                    
                    # Update severity if LLM suggests different level
                    llm_severity = result.get('severity')
                    if llm_severity in ['high', 'medium', 'low']:
                        original_conflict.severity = llm_severity
                    
                    validated.append(original_conflict)
            
            return validated
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM validation response: {e}")
            return conflicts  # Return original on parse failure
        
        except Exception as e:
            logger.error(f"LLM validation error: {e}")
            return conflicts  # Return original on error
    
    def generate_conflict_report(self) -> Dict:
        """Generate comprehensive conflict report"""
        
        report = {
            'total_conflicts': len(self.conflicts),
            'by_severity': self.count_by_severity(),
            'by_type': self.count_by_type(),
            'by_detection_method': self.count_by_detection_method(),
            'conflicts': []
        }
        
        for c in self.conflicts:
            doc1 = self.analyzer.documents.get(c.doc1_id)
            doc2 = self.analyzer.documents.get(c.doc2_id)
            
            report['conflicts'].append({
                'type': c.type,
                'severity': c.severity,
                'confidence': c.confidence,
                'detected_by': c.detected_by,
                'doc1': doc1.filename if doc1 else c.doc1_id,
                'doc2': doc2.filename if doc2 else c.doc2_id,
                'description': c.description,
                'evidence': c.evidence,
                'suggested_resolution': c.suggested_resolution
            })
        
        return report
    
    def count_by_severity(self) -> Dict[str, int]:
        """Count conflicts by severity"""
        counts = {'high': 0, 'medium': 0, 'low': 0}
        for conflict in self.conflicts:
            counts[conflict.severity] += 1
        return counts
    
    def count_by_type(self) -> Dict[str, int]:
        """Count conflicts by type"""
        counts = {}
        for conflict in self.conflicts:
            counts[conflict.type] = counts.get(conflict.type, 0) + 1
        return counts
    
    def count_by_detection_method(self) -> Dict[str, int]:
        """Count conflicts by detection method"""
        counts = {}
        for conflict in self.conflicts:
            counts[conflict.detected_by] = counts.get(conflict.detected_by, 0) + 1
        return counts