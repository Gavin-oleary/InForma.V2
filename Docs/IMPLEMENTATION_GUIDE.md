# Conflict Detection - Implementation Guide

**Quick Start Guide for Applying Improvements**

This document provides the exact code changes to implement the Priority 0 (Critical) fixes from the improvement recommendations. These changes can be applied immediately for a 60-70% reduction in false positives.

---

## File: conflict_detector.py

### Change 1: Add Constants at Top of File

**Location:** After imports, before class definitions (around line 15)

**Add this code:**
```python
# Stopwords to filter out from pattern matching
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
```

---

### Change 2: Update Pattern List

**Location:** Line 243 in `detect_pattern_conflicts` method

**Replace:**
```python
requirement_patterns = [
    # SHALL vs SHALL NOT
    (r'SHALL\s+NOT\s+(\w+)', r'SHALL\s+(?!NOT\s)(\w+)', 'contradictory_requirement'),
    # MUST vs MUST NOT
    (r'MUST\s+NOT\s+BE\s+(\w+)', r'MUST\s+BE\s+(\w+)', 'contradictory_requirement'),
    # Version mismatch
    (r'version\s+(\d+\.\d+)', r'version\s+(\d+\.\d+)', 'version_mismatch'),
]
```

**With:**
```python
requirement_patterns = [
    # SHALL vs SHALL NOT - capture full phrase
    (r'SHALL\s+NOT\s+(\w+(?:\s+\w+){0,3})', r'SHALL\s+(?!NOT\s)(\w+(?:\s+\w+){0,3})', 'contradictory_requirement'),
    # MUST vs MUST NOT - capture full phrase
    (r'MUST\s+NOT\s+BE\s+(\w+(?:\s+\w+){0,3})', r'MUST\s+BE\s+(\w+(?:\s+\w+){0,3})', 'contradictory_requirement'),
    # REMOVED: Version mismatch pattern - too many false positives
]
```

---

### Change 3: Add Word Filtering Helper Method

**Location:** Add this new method to the `ConflictDetectionService` class (around line 540, before `deduplicate_and_rank`)

**Add this method:**
```python
    def _filter_meaningful_words(self, words: Set[str]) -> Set[str]:
        """
        Filter out stopwords, short words, and meaningless terms
        
        Args:
            words: Set of words to filter
            
        Returns:
            Set of meaningful words
        """
        meaningful = set()
        
        for word in words:
            # Skip if too short
            if len(word) < 4:
                continue
            
            # Skip if stopword
            if word.lower() in STOPWORDS:
                continue
            
            # Skip if just digits
            if word.isdigit():
                continue
            
            # Must contain letters
            if not any(c.isalpha() for c in word):
                continue
            
            meaningful.add(word)
        
        return meaningful
```

---

### Change 4: Add Context Difference Checker

**Location:** Add this new method to the `ConflictDetectionService` class (after `_filter_meaningful_words`)

**Add this method:**
```python
    def _are_contexts_meaningfully_different(self, context1: str, context2: str) -> bool:
        """
        Check if contexts represent genuinely different statements
        
        Args:
            context1: First context string
            context2: Second context string
            
        Returns:
            True if contexts are meaningfully different
        """
        # Normalize for comparison
        norm1 = ' '.join(context1.lower().split())
        norm2 = ' '.join(context2.lower().split())
        
        # If nearly identical, not a conflict
        similarity = SequenceMatcher(None, norm1, norm2).ratio()
        if similarity > 0.90:
            return False
        
        # Check for opposite meanings (positive vs negative)
        positive_indicators = ['shall ', 'must ', 'required', 'will ']
        negative_indicators = ['shall not', 'must not', 'prohibited', 'forbidden', 'will not']
        
        has_positive_1 = any(ind in norm1 for ind in positive_indicators)
        has_negative_1 = any(ind in norm1 for ind in negative_indicators)
        has_positive_2 = any(ind in norm2 for ind in positive_indicators)
        has_negative_2 = any(ind in norm2 for ind in negative_indicators)
        
        # Real conflict: one positive, one negative
        is_opposite = (has_positive_1 and has_negative_2) or (has_negative_1 and has_positive_2)
        
        # If both are positive or both are negative, likely saying the same thing
        if (has_positive_1 and has_positive_2) or (has_negative_1 and has_negative_2):
            return False
        
        return is_opposite
```

---

### Change 5: Improve Context Extraction

**Location:** Line 423 in `_extract_context` method

**Replace:**
```python
def _extract_context(self, doc: 'Document', term: str, window: int = 100) -> str:
    """Extract context around term"""
    
    content = doc.content.lower()
    start = max(0, content.find(term) - window)
    end = min(len(content), content.find(term) + len(term) + window)
    
    return content[start:end]
```

**With:**
```python
def _extract_context(self, doc: 'Document', term: str, window: int = 250) -> str:
    """
    Extract context around term, preferring complete sentences
    
    Args:
        doc: Document to extract from
        term: Term to find context around
        window: Character window size (default 250, up from 100)
        
    Returns:
        Context string around the term
    """
    content = doc.content.lower()
    term_pos = content.find(term.lower())
    
    if term_pos == -1:
        return ""
    
    # Initial window
    start = max(0, term_pos - window)
    end = min(len(content), term_pos + len(term) + window)
    context = content[start:end]
    
    # Try to expand to sentence boundaries
    # Find previous sentence start
    sentence_markers = ['. ', '! ', '? ', '\n\n']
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
    
    return context.strip()
```

---

### Change 6: Update Pattern Conflict Detection Logic

**Location:** Lines 277-299 in `detect_pattern_conflicts` method

**Replace this section:**
```python
            if all_contradictions:
                # Take first contradiction found
                term = list(all_contradictions)[0]
                
                # Extract context
                context1 = self._extract_context(doc1, term)
                context2 = self._extract_context(doc2, term)
                
                # Calculate text similarity
                similarity = self._text_similarity(context1, context2)
                
                # If contexts are very similar, likely same requirement (false positive)
                if similarity < 0.70:
                    # Build evidence
                    evidence = [
                        f'{doc1.filename}: {context1[:100]}...',
                        f'{doc2.filename}: {context2[:100]}...'
                    ]
                    
                    conflicts.append(Conflict(
                        type=conflict_type,
                        severity='medium',
                        doc1_id=doc1.id,
                        doc2_id=doc2.id,
                        description=f'Contradictory requirements for: {term}',
                        evidence=evidence,
                        suggested_resolution='Review requirements and resolve contradiction',
                        confidence=0.75,
                        detected_by='pattern_based'
                    ))
```

**With:**
```python
            if all_contradictions:
                # Filter out meaningless words
                meaningful_contradictions = self._filter_meaningful_words(all_contradictions)
                
                if not meaningful_contradictions:
                    continue  # Skip if no meaningful contradictions
                
                # Take first meaningful contradiction
                term = list(meaningful_contradictions)[0]
                
                # Extract larger context with sentence boundaries
                context1 = self._extract_context(doc1, term, window=250)
                context2 = self._extract_context(doc2, term, window=250)
                
                if not context1 or not context2:
                    continue  # Skip if context extraction failed
                
                # Calculate text similarity with stricter threshold
                similarity = self._text_similarity(context1, context2)
                
                # Check if contexts are meaningfully different
                # New threshold: 0.92 (stricter than previous 0.70)
                if similarity < 0.92:
                    # Additional check: are they actually opposite statements?
                    if not self._are_contexts_meaningfully_different(context1, context2):
                        continue  # Skip false positive
                    
                    # Build evidence with better formatting
                    evidence = [
                        f'{doc1.filename}: ...{context1[:150]}...',
                        f'{doc2.filename}: ...{context2[:150]}...'
                    ]
                    
                    # Calculate confidence based on how different contexts are
                    confidence_base = 0.75
                    # Lower similarity = higher confidence it's a real conflict
                    confidence_bonus = (0.92 - similarity) * 0.3
                    final_confidence = min(0.95, confidence_base + confidence_bonus)
                    
                    conflicts.append(Conflict(
                        type=conflict_type,
                        severity='medium',
                        doc1_id=doc1.id,
                        doc2_id=doc2.id,
                        description=f'Contradictory requirements for: {term}',
                        evidence=evidence,
                        suggested_resolution=f'Review and reconcile conflicting requirements about "{term}"',
                        confidence=final_confidence,
                        detected_by='pattern_based'
                    ))
```

---

### Change 7: Fix or Remove Data Inconsistencies Method

**Location:** Lines 147-176

**Option A - Quick Fix (Remove functionality):**

Replace the entire method with:
```python
async def detect_data_inconsistencies(self) -> List[Conflict]:
    """
    Detect same entity with different values across documents
    
    Note: Currently not implemented. This method is a placeholder for future enhancement.
    Proper implementation would require entity value tracking and comparison.
    """
    
    # TODO: Implement entity value comparison
    # For now, return empty list rather than generating false positives
    return []
```

**Option B - Proper Implementation (Recommended):**

Replace the entire method with:
```python
async def detect_data_inconsistencies(self) -> List[Conflict]:
    """
    Detect same entity with different values across documents
    
    Example: Document A says "max temp: 80°C", Document B says "max temp: 90°C"
    """
    
    conflicts = []
    
    # Track numeric values with their contexts
    from collections import defaultdict
    value_contexts = defaultdict(lambda: defaultdict(list))
    
    # Patterns to capture parameter: value pairs
    value_patterns = [
        r'(\w+(?:\s+\w+){0,3})\s*:\s*([0-9.]+\s*[A-Za-z°%]*)',  # "Temp: 80°C"
        r'(\w+(?:\s+\w+){0,3})\s+(?:is|are|=|equals?)\s+([0-9.]+\s*[A-Za-z°%]*)',  # "Temp is 80"
        r'(\w+(?:\s+\w+){0,3})\s+(?:shall|must)\s+(?:be|equal)\s+([0-9.]+\s*[A-Za-z°%]*)',  # "Temp shall be 80"
    ]
    
    for doc_id, doc in self.analyzer.documents.items():
        content = doc.content[:10000]  # First 10K chars
        
        for pattern in value_patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                parameter = match.group(1).strip().lower()
                value = match.group(2).strip()
                
                # Normalize parameter name (remove extra spaces)
                param_normalized = re.sub(r'\s+', ' ', parameter)
                
                # Skip very generic parameters
                if param_normalized in ['value', 'number', 'amount', 'size']:
                    continue
                
                value_contexts[param_normalized][value].append({
                    'doc_id': doc_id,
                    'doc_name': doc.filename,
                    'context': match.group(0)
                })
    
    # Find conflicting values for same parameter
    for parameter, values_dict in value_contexts.items():
        if len(values_dict) <= 1:
            continue  # No conflict if only one value
        
        # Check if parameter appears in multiple documents
        all_docs = set()
        for contexts_list in values_dict.values():
            all_docs.update(c['doc_id'] for c in contexts_list)
        
        if len(all_docs) <= 1:
            continue  # No conflict if only in one document
        
        # Create conflict for first pair of different values
        values_list = list(values_dict.keys())
        
        docs_with_v1 = [c for c in values_dict[values_list[0]]]
        docs_with_v2 = [c for c in values_dict[values_list[1]]]
        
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
            suggested_resolution=f'Verify correct value for "{parameter}" with SMEs and standardize',
            confidence=0.70,  # Medium confidence
            detected_by='rule_based'
        ))
    
    return conflicts
```

---

### Change 8: Improve Broken Cross-Reference Detection

**Location:** Lines 211-241 in `detect_broken_cross_references`

**Replace:**
```python
    async def detect_broken_cross_references(self) -> List[Conflict]:
        """Detect references to document IDs that don't exist in content"""
        
        conflicts = []
        
        # Build set of known document IDs
        doc_ids = set(self.analyzer.documents.keys())
        
        # Pattern to match document IDs in text
        doc_id_pattern = r'\b([A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?)\b'
        
        for doc_id, doc in self.analyzer.documents.items():
            # Search in first 10,000 characters
            content = doc.content[:10000]
            
            # Find all document ID references
            for match in re.finditer(doc_id_pattern, content):
                ref_id = match.group(1)
                
                # Skip if it's the document's own ID
                if ref_id in doc.filename:
                    continue
                
                # Check if reference exists
                if ref_id not in doc_ids:
                    conflicts.append(Conflict(
                        type='broken_cross_reference',
                        severity='medium',
                        doc1_id=doc_id,
                        doc2_id=ref_id,
                        description=f'{doc.filename} references non-existent document {ref_id}',
                        evidence=[f'Reference to {ref_id} found in document content'],
                        suggested_resolution=f'Locate document {ref_id} or remove reference',
                        confidence=0.80,
                        detected_by='rule_based'
                    ))
        
        return conflicts
```

**With:**
```python
    async def detect_broken_cross_references(self) -> List[Conflict]:
        """
        Enhanced detection of references to non-existent documents
        - Searches more content (50K vs 10K)
        - Uses multiple ID patterns
        - Filters out negative contexts (obsolete, example, etc.)
        """
        
        conflicts = []
        
        # Build comprehensive set of known document IDs
        doc_ids = set(self.analyzer.documents.keys())
        known_patterns = set()
        
        # Extract IDs from all filenames
        for doc in self.analyzer.documents.values():
            for pattern in [r'([A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?)', 
                          r'([A-Z]{2,6}-\d{2,6}[a-zA-Z]?)']:
                matches = re.findall(pattern, doc.filename)
                known_patterns.update(matches)
        
        # Multiple ID patterns to check
        id_patterns = [
            r'\b([A-Z]{1,6}-[A-Z]-\d{2,6}[a-zA-Z]?)\b',  # WI-A-1234
            r'\b([A-Z]{2,6}-\d{2,6}[a-zA-Z]?)\b',        # WI-1234
        ]
        
        # Negative contexts to filter out
        negative_contexts = [
            'do not use',
            'obsolete',
            'deprecated',
            'superseded',
            'replaced by',
            'example:',
            'e.g.',
            'for instance',
            'such as',
        ]
        
        for doc_id, doc in self.analyzer.documents.items():
            # Search more content (50K instead of 10K)
            content = doc.content[:50000]
            
            found_refs = set()
            
            # Try all patterns
            for pattern in id_patterns:
                for match in re.finditer(pattern, content):
                    ref_id = match.group(1)
                    
                    # Skip if it's the document's own ID
                    if ref_id in doc.filename or ref_id == doc_id:
                        continue
                    
                    # Get context around reference
                    context_start = max(0, match.start() - 50)
                    context_end = min(len(content), match.end() + 50)
                    context = content[context_start:context_end].lower()
                    
                    # Skip if in negative context
                    if any(neg in context for neg in negative_contexts):
                        continue
                    
                    found_refs.add(ref_id)
            
            # Check if references exist
            for ref in found_refs:
                if ref not in doc_ids and ref not in known_patterns:
                    conflicts.append(Conflict(
                        type='broken_cross_reference',
                        severity='medium',
                        doc1_id=doc_id,
                        doc2_id=ref,
                        description=f'{doc.filename} references non-existent document {ref_id}',
                        evidence=[f'Reference to {ref_id} found in document content'],
                        suggested_resolution=f'Verify if {ref_id} exists outside document set, or is obsolete/example reference',
                        confidence=0.75,  # Slightly lower confidence due to possible external docs
                        detected_by='rule_based'
                    ))
        
        return conflicts
```

---

## Testing the Changes

After applying these changes, test with this script:

```python
# test_improvements.py

import asyncio
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.conflict_detector import ConflictDetectionService
from src.core.document_processor import DistributedDocumentAnalyzer


async def test_improvements():
    """Test that improvements reduce false positives"""
    
    print("Testing conflict detection improvements...")
    print("=" * 60)
    
    # Load your test data
    output_dir = Path("path/to/your/output/directory")
    
    # Initialize
    analyzer = DistributedDocumentAnalyzer(source_directory="path/to/docs")
    
    # TODO: Load documents from checkpoint
    # analyzer.documents = load_documents()
    
    detector = ConflictDetectionService(analyzer, llm_caller=None)
    
    # Test word filtering
    print("\n1. Testing word filtering...")
    test_words = {'be', 'terminate', 'use', 'encrypt', 'go', 'verify', 'x'}
    filtered = detector._filter_meaningful_words(test_words)
    print(f"   Input: {test_words}")
    print(f"   Filtered: {filtered}")
    assert 'be' not in filtered, "Stopword 'be' should be filtered"
    assert 'terminate' in filtered, "Meaningful word 'terminate' should remain"
    assert 'x' not in filtered, "Single char should be filtered"
    print("   ✓ Word filtering working correctly")
    
    # Test context difference detection
    print("\n2. Testing context difference detection...")
    same_context = ("SHALL VERIFY ALL DOCUMENTS", "SHALL VERIFY ALL DOCUMENTS")
    diff_context = ("SHALL terminate on error", "SHALL NOT terminate on error")
    
    same_result = detector._are_contexts_meaningfully_different(*same_context)
    diff_result = detector._are_contexts_meaningfully_different(*diff_context)
    
    assert not same_result, "Identical contexts should not be flagged as different"
    assert diff_result, "Opposite contexts should be flagged as different"
    print("   ✓ Context difference detection working correctly")
    
    # Test pattern detection
    print("\n3. Testing pattern detection...")
    conflicts = await detector.detect_pattern_conflicts()
    print(f"   Pattern conflicts detected: {len(conflicts)}")
    
    # Count by type
    by_type = {}
    for c in conflicts:
        by_type[c.type] = by_type.get(c.type, 0) + 1
    
    print(f"   By type: {by_type}")
    
    # Verify version_mismatch is gone
    assert 'version_mismatch' not in by_type, "Version mismatch conflicts should be removed"
    print("   ✓ Version mismatch pattern removed")
    
    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("\nExpected improvements:")
    print("- Fewer total conflicts")
    print("- No meaningless single-word conflicts")
    print("- No version mismatch false positives")
    print("- Higher quality conflicts overall")


if __name__ == "__main__":
    asyncio.run(test_improvements())
```

---

## Expected Results

### Before Changes
```
Conflict Detection Results:
- Total conflicts: 12,645
- Pattern-based: 11,963 (94.6%)
- Rule-based: 682 (5.4%)
- False positive rate: ~94%

Common false positives:
- "Contradictory requirements for: be"
- "Contradictory requirements for: use"
- "Version mismatch: 2.0 vs 3.0" (from same document!)
- Identical boilerplate flagged as conflicts
```

### After Changes
```
Conflict Detection Results:
- Total conflicts: ~3,500-4,500
- Pattern-based: ~3,000-4,000 (reduced by 67%)
- Rule-based: ~500-1,000 (improved accuracy)
- False positive rate: ~30-40%

Improvements:
✓ No single-letter/stopword conflicts
✓ No nonsensical version conflicts
✓ Identical text not flagged
✓ Better context windows
✓ More accurate cross-reference detection
```

---

## Rollback Plan

If you need to revert changes:

1. **Git rollback:**
   ```bash
   git checkout conflict_detector.py
   ```

2. **Or keep backup:**
   ```bash
   cp conflict_detector.py conflict_detector.py.backup
   # Apply changes
   # If issues:
   cp conflict_detector.py.backup conflict_detector.py
   ```

---

## Next Steps

After applying these P0 changes:

1. **Validate** with your document set
2. **Measure** false positive reduction
3. **Document** remaining issues
4. **Proceed** to P1 improvements (semantic similarity, etc.)

---

## Support

If you encounter issues:

1. Check that all imports are correct
2. Verify method signatures match
3. Test with small document set first
4. Add logging to debug:
   ```python
   logger.info(f"Filtered {len(all_contradictions)} to {len(meaningful_contradictions)}")
   ```

---

## Quick Checklist

- [ ] Add STOPWORDS constant
- [ ] Update pattern list (remove version pattern)
- [ ] Add _filter_meaningful_words method
- [ ] Add _are_contexts_meaningfully_different method
- [ ] Update _extract_context method
- [ ] Update pattern conflict detection logic
- [ ] Fix detect_data_inconsistencies (choose Option A or B)
- [ ] Improve detect_broken_cross_references
- [ ] Run tests
- [ ] Measure improvement

**Estimated time to apply all changes: 2-3 hours**
