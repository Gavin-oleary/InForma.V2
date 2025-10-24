# User Prompts & Interactive Flow Guide

## Overview

The pipeline now includes **smart gatekeeping prompts** for optional phases to help you make informed decisions about which phases to run.

## 🤖 Interactive Session (Phase 01)

### When You'll See This Prompt
After **Phase 00: Preprocessing** completes successfully.

### What It Offers
A 5-10 minute Q&A session where the LLM asks targeted questions to understand:
- **Purpose**: What is your document collection used for?
- **Domain**: What industry or sector does it belong to?
- **Organization**: How are documents structured (departments, locations, types)?
- **Context**: Any special characteristics or requirements?

### Benefits
✅ **Improved Accuracy**: Better metadata extraction  
✅ **Smarter Schema**: More relevant taxonomy discovery  
✅ **Better Entities**: Enhanced entity recognition  
✅ **Quality Graphs**: Richer knowledge graph connections

### When to Run
- ✅ First time analyzing a new corpus
- ✅ Complex or specialized domain
- ✅ Mixed document sources
- ✅ You want maximum accuracy

### When to Skip
- ❌ Time-sensitive analysis
- ❌ Already ran it once and provided clarifications
- ❌ Simple, well-structured corpus
- ❌ Running in automated/batch mode

### Your Options
```
🤖 INTERACTIVE CORPUS UNDERSTANDING SESSION
...
Run interactive session? [y/n/e(xit)]:
  y - Run the session now
  n - Skip and use default heuristics
  e - Exit pipeline and resume later
```

### How It Works
1. **Answer Questions**: 3-5 questions per iteration
2. **Real-Time Feedback**: See your "Objective Score" and "Quality Score" update
3. **Adaptive Narratives**: Watch the system build understanding progressively
4. **Threshold Checking**: Automatically suggests improvements if score < 85%
5. **Complete or Continue**: Choose to proceed or continue for higher quality

### Scoring System

**Objective Score (85% threshold required):**
- Coherence (40%) - Logical, well-structured answers
- Grounding (35%) - References to observable patterns
- Consistency (25%) - No contradictions

**Quality Score (for ranking):**
- Completeness (50%) - Thoroughness of responses
- Specificity (30%) - Detailed vs. generic answers
- LLM Confidence (20%) - System confidence in understanding

### Example Session Flow

```
🤖 INTERACTIVE CORPUS UNDERSTANDING - Iteration 1/10
================================================================================

📊 PROGRESS METRICS:
  Objective Score: [████░░░░░░] 40% (Threshold: 85%)
  Quality Score:   [███░░░░░░░] 30%
  Questions:       3/3 answered

📚 EVOLVING UNDERSTANDING:

  Purpose Narrative:
    The corpus contains technical procedures and work instructions for a 
    manufacturing facility...

  Structural Narrative:
    Documents are organized by department (E-series for Engineering, K-series 
    for Quality) with revision tracking...

================================================================================

❓ Question 1/3:
What specific departments or divisions use these documents?

💡 Context: To understand organizational structure

Your answer: [Your detailed response here]
```

---

## 🔍 Conflict Detection (Phase 09)

### When You'll See This Prompt
Before **Phase 09: Conflict Detection** starts (after Phase 08: Generate Reports).

### What It Offers
Comprehensive analysis for:
- **Contradictory Requirements**: "SHALL" vs "SHALL NOT"
- **Data Inconsistencies**: Conflicting numeric values
- **Broken Cross-References**: Invalid document references
- **Version Mismatches**: Different versions cited

### Time Estimates
- < 100 documents: ~2-5 minutes
- 100-500 documents: ~5-15 minutes
- 500-1000 documents: ~15-30 minutes
- 1000+ documents: ~30-60 minutes

### When to Run
- ✅ Documents have version control
- ✅ Multiple departments/sources
- ✅ Regulatory compliance requirements
- ✅ Large corpus with potential overlaps
- ✅ Need quality assurance report

### When to Skip
- ❌ Single-source, authoritative documents
- ❌ Time-sensitive analysis
- ❌ Documents are already validated
- ❌ Small corpus with no cross-references

### Your Options
```
🔍 CONFLICT DETECTION (Optional)
...
Run conflict detection? [y/n]:
  y - Analyze for conflicts (recommended)
  n - Skip and complete pipeline
```

---

## 🚫 Non-Interactive Mode

### Usage
```bash
python scripts/run_pipeline.py --source ./documents --non-interactive
```

### What It Does
- **Skips Phase 01**: Uses heuristic-based corpus understanding
- **Skips Phase 09**: No conflict detection
- **Auto-Proceeds**: No user prompts during execution

### When to Use
- ✅ Automated/scheduled pipeline runs
- ✅ CI/CD integration
- ✅ Batch processing multiple corpora
- ✅ Quick preliminary analysis
- ✅ Second+ run with clarifications file

### Example Workflow
```bash
# First run: Interactive (answer questions, save clarifications)
python scripts/run_pipeline.py --source ./docs

# Subsequent runs: Non-interactive (use saved clarifications)
python scripts/run_pipeline.py --source ./docs \
  --phase phase_01_interactive_engagement \
  --clarifications output/clarification_questions.json
  
python scripts/run_pipeline.py --source ./docs \
  --resume --non-interactive
```

---

## 💡 Best Practices

### First-Time Analysis
1. ✅ Run **with interactive session** (Phase 01)
2. ✅ Answer questions thoughtfully (aim for 30-50 words)
3. ✅ Reference specific document patterns you observe
4. ✅ Save the `clarification_questions.json` file
5. ✅ Run **conflict detection** (Phase 09) if applicable

### Subsequent Runs
1. ✅ Use `--clarifications` flag with saved answers
2. ✅ Run with `--non-interactive` if no changes
3. ✅ Skip conflict detection if already validated
4. ✅ Use `--resume` to continue from checkpoint

### CI/CD Integration
```bash
# Automated pipeline with saved clarifications
python scripts/run_pipeline.py \
  --source ./documents \
  --non-interactive \
  --clarifications ./config/clarifications.json \
  --output ./output
```

---

## 🎯 Decision Tree

```
Start Pipeline
│
├─> Phase 00: Preprocessing ✓
│
├─> 🤖 Prompt: Run Interactive Session?
│   ├─> YES → Phase 01: Interactive Engagement
│   │   ├─> Answer Questions
│   │   ├─> Build Understanding (Objective + Quality Scores)
│   │   ├─> Reach 85% threshold? → Proceed
│   │   └─> Below threshold? → Continue or Skip
│   │
│   └─> NO → Skip to Phase 02 (use heuristics)
│
├─> Phase 02-08: Core Pipeline ✓
│
├─> 🔍 Prompt: Run Conflict Detection?
│   ├─> YES → Phase 09: Conflict Detection
│   │   └─> Generate conflict report
│   │
│   └─> NO → Complete Pipeline
│
└─> Done! 🎉
```

---

## 📝 Summary

| Phase | Optional? | Prompt Location | Skip With | Duration |
|-------|-----------|-----------------|-----------|----------|
| Phase 01: Interactive | ✅ Yes | After Phase 00 | `--non-interactive` or answer 'n' | 5-10 min |
| Phase 09: Conflict | ✅ Yes | Before Phase 09 | `--non-interactive` or answer 'n' | 1-30 min |
| All Others | ❌ No | N/A | N/A | ~10 min total |

**Total Time:**
- Minimal: ~10 minutes (skip optional phases)
- Standard: ~15-20 minutes (with interactive session)
- Complete: ~20-40 minutes (all phases + conflict detection)

