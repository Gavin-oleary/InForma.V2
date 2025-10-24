📋 COMPREHENSIVE EXECUTION PLAN
Document Analysis Pipeline Refactoring v2.0
🎯 EXECUTIVE SUMMARY
What We're Building:
Renumbered phases (01↔02 swap, 07-09 reorder)
Interactive Session Pattern with real-time two-tiered scoring
Adaptive narratives that evolve and ingest into VDB
User prompts at decision points
Invalidation warnings for data freshness
Rich progress tracking for long-running phases
Key Innovations:
✨ Discovery-mode confidence scoring (no circular logic)
✨ Real-time feedback with objective + quality scores
✨ Narratives as meta-documents in VDB
✨ Professional user experience with clear decision points
Timeline: 6 weeks (240 hours) | Assumes 8-hour work days
Breaking Changes: Yes (checkpoint format, phase numbers)
📦 PHASE 1: INFRASTRUCTURE & RENUMBERING
Duration: 5 days | Risk: Low
GOAL: Reorganize phases to match logical execution order
Task 1.1: Rename Phase Files ✏️
Duration: 1 hour
[ ] Backup current codebase (create git branch: feature/pipeline-refactor-v2)
[ ] Rename files:
  src/pipeline/phase_02_interactive_engagement.py → phase_01_interactive_engagement.py
  src/pipeline/phase_01_schema_discovery.py       → phase_02_schema_discovery.py
  src/pipeline/phase_08_knowledge_graph.py        → phase_07_knowledge_graph.py
  src/pipeline/phase_09_generate_reports.py       → phase_08_generate_reports.py
  src/pipeline/phase_07_conflict_detection.py     → phase_09_conflict_detection.py
[ ] Verification: All files renamed, no duplicates

Task 1.2: Update Orchestrator 🎭
Duration: 2 hours
[ ] Update scripts/run_pipeline.py PHASES list:
  PHASES = [
      ("phase_00_preprocessing", "run_preprocessing"),
      ("phase_01_interactive_engagement", "run_interactive_engagement"),  # SWAPPED
      ("phase_02_schema_discovery", "run_schema_discovery"),              # SWAPPED
      ("phase_03_baseline_extraction", "run_baseline_extraction"),
      ("phase_04_llm_enrichment", "run_llm_enrichment"),
      ("phase_05_artifact_creation", "run_artifact_creation"),
      ("phase_06_vector_population", "run_vector_population"),
      ("phase_07_knowledge_graph", "run_knowledge_graph"),                # RENAMED
      ("phase_08_generate_reports", "run_generate_reports"),              # RENAMED
      ("phase_09_conflict_detection", "run_conflict_detection"),          # RENAMED
  ]

  [ ] Update help text and phase descriptions
  [ ] Update phase number → name mapping
  [ ] Test: python scripts/run_pipeline.py --help shows correct order

  Task 1.3: Update State Manager 💾
Duration: 3 hours
[ ] Modify checkpoint naming in src/utils/state_manager.py
  def get_checkpoint_path(self, phase_num: str):
      """Phase-numbered checkpoints: 00_completed_checkpoint"""
      # Example: reports/.checkpoints/00_completed_checkpoint
      # Example: reports/.checkpoints/01_completed_checkpoint
      return self.checkpoint_dir / f"{phase_num}_completed_checkpoint"
[ ] Update save_checkpoint() to use new naming
[ ] Update load_checkpoint() to use new naming
[ ] Add legacy checkpoint detection
  def detect_legacy_checkpoints(self):
      """Warn about old checkpoint format"""
      legacy_names = ['documents_enriched', 'schema', 'engagement']
      if any((self.checkpoint_dir / name).exists() for name in legacy_names):
          return True
      return False
[ ] Add migration warning to load_state()
  if self.detect_legacy_checkpoints():
      print("\n⚠️  LEGACY CHECKPOINTS DETECTED")
      print("This version uses new phase numbering.")
      print("Recommendation: Start fresh with --force\n")
      response = input("Continue with old checkpoints? [y/N]: ")
      if response.lower() != 'y':
          sys.exit(0)
[ ] Test: Create checkpoint, verify naming format

Task 1.4: Update All Phase Files 📄
Duration: 4 hours
For EACH phase file (00-09):
[ ] Phase 00: Update next phase message
  print("Next phase: 01_interactive_engagement.py")
[ ] Phase 01 (was 02): Update prerequisite checks
  if not state_manager.is_phase_completed("00_preprocessing"):
      raise RuntimeError("Preprocessing not completed")
[ ] Phase 02 (was 01): Update prerequisite checks
  required_phases = ["00_preprocessing", "01_interactive_engagement"]
[ ] Phase 03-06: Update prerequisite lists
[ ] Phase 07 (was 08): Update all references
[ ] Phase 08 (was 09): Update all references
[ ] Phase 09 (was 07): Update all references
  required_phases = ["00_preprocessing", "01_interactive_engagement", 
                     "02_schema_discovery", ..., "08_generate_reports"]
[ ] Update all mark_phase_started() calls with new numbers
[ ] Update all mark_phase_completed() calls with new numbers
[ ] Update all "Next phase" print statements
Verification Checklist:
[ ] All phase files updated
[ ] No references to old phase numbers in code
[ ] All prerequisite checks correct

Task 1.5: Basic Testing 🧪
Duration: 4 hours
[ ] Test 1: Clean run (delete all checkpoints)
  python scripts/run_pipeline.py --source test_docs --output test_output --stop-after phase_02_schema_discovery --force
[ ] Verify Phase 00 → 01 → 02 execution order
[ ] Check checkpoint names: 00_completed_checkpoint, 01_completed_checkpoint, 02_completed_checkpoint
[ ] Test 2: Phase resumption
  # Stop after phase 02
  # Then resume
  python scripts/run_pipeline.py --source test_docs --output test_output
[ ] Verify phases 00-02 skipped
[ ] Verify phase 03 starts correctly
[ ] Test 3: Legacy checkpoint warning
[ ] Create old-format checkpoint manually
[ ] Run pipeline
[ ] Verify warning displays
[ ] Test 4: Full pipeline run (00-09)
  python scripts/run_pipeline.py --source test_docs --output test_output --force
[ ] All phases complete in order
[ ] Checkpoints created with new names
[ ] No errors

Success Criteria:
✅ All tests pass
✅ Checkpoint system works
✅ Phase order correct
✅ Legacy warning functional


PHASE 2: INTERACTIVE SESSION PATTERN
Duration: 8 days | Risk: Medium
GOAL: Real-time interactive loop with two-tiered discovery-mode scoring
Task 2.1: Compute Basic Observable Stats 📊
Duration: 2 hours
Modify Phase 00 to compute observable facts:
[ ] Add to phase_00_preprocessing.py (end of phase)
  # After document ingestion
  print("\nStep 5: Computing observable corpus statistics...")
  basic_stats = compute_basic_stats(analyzer.documents)
  state_manager.save_checkpoint("basic_corpus_stats", basic_stats)
  print(f"  ✓ Computed stats for {total_docs} documents")
[ ] Create src/utils/corpus_stats.py:
  def compute_basic_stats(documents):
      """Compute observable facts (no interpretation)"""
      return {
          'total_documents': len(documents),
          'file_extensions': count_extensions(documents),
          'filename_prefixes': extract_prefixes(documents),
          'filename_suffixes': extract_suffixes(documents),
          'structural_elements': {
              'has_sections': count_docs_with_sections(documents),
              'has_tables': count_docs_with_tables(documents),
              'avg_word_count': calculate_avg_word_count(documents),
              'avg_sections': calculate_avg_sections(documents)
          },
          'content_patterns': {
              'contains_revision_markers': count_revision_markers(documents),
              'contains_approval_keywords': count_approval_keywords(documents),
              'contains_location_refs': count_location_refs(documents)
          }
      }
[ ] Implement helper functions for each stat type
[ ] Test: Verify stats computed correctly on test corpus

Task 2.2: Create Interactive Session Class 🎭
Duration: 6 hours
[ ] Create src/core/interactive_session.py:
class InteractiveSession:
    """
    Manages interactive Q&A loop with real-time scoring
    """
    
    def __init__(self, documents, llm_caller, basic_stats):
        self.documents = documents
        self.llm_caller = llm_caller
        self.basic_stats = basic_stats
        
        # Session state
        self.iteration = 1
        self.max_iterations = 10
        self.qa_history = []
        
        # Scores
        self.objective_score = 0.0
        self.quality_score = 0.0
        
        # Narratives
        self.purpose_narrative = ""
        self.structural_narrative = ""
        
        # Corpus knowledge
        self.corpus_knowledge = CorpusKnowledge()

Core Methods:
[ ] async def run_session() - Main loop
  async def run_session(self):
      """Main interactive loop"""
      print("\n🤖 Interactive Corpus Understanding Session")
      print("="*80)
      
      while not self.should_exit():
          # Display progress
          self.display_progress()
          
          # Generate questions
          questions = await self.generate_questions()
          
          # Collect answers
          answers = self.collect_answers(questions)
          
          # Update understanding
          await self.update_understanding(answers)
          
          # Check exit
          if self.check_threshold():
              if self.confirm_exit():
                  break
          
          self.iteration += 1
      
      return self.corpus_knowledge

[ ] async def generate_questions() - Question generation
  async def generate_questions(self):
      """Generate questions based on iteration"""
      if self.iteration == 1:
          return await self.generate_broad_questions()
      else:
          return await self.generate_followup_questions()
[ ] def collect_answers() - User input
  def collect_answers(self, questions):
      """Present questions and collect answers"""
      answers = []
      for i, q in enumerate(questions, 1):
          print(f"\n❓ Question {i}/{len(questions)}:")
          print(f"\n{q.question}")
          print(f"\nContext: {q.context}")
          
          if q.suggested_answers:
              for j, suggestion in enumerate(q.suggested_answers, 1):
                  print(f"  {j}. {suggestion}")
          
          answer = input("\nYour answer: ")
          answers.append(answer)
      
      return answers
[ ] async def update_understanding() - Process answers
[ ] def should_exit() - Exit condition check
[ ] def check_threshold() - Threshold verification
[ ] def confirm_exit() - User confirmation
Test: Create mock session, verify loop logic      

Task 2.3: Implement Question Generation ❓
Duration: 4 hours
[ ] Broad Questions (Iteration 1):
  async def generate_broad_questions(self):
      """Initial high-level questions"""
      prompt = f"""
      Corpus has {self.basic_stats['total_documents']} documents.
      File types: {self.basic_stats['file_extensions']}
      Common prefixes: {self.basic_stats['filename_prefixes']}
      
      Generate 3-5 broad questions about:
      1. Overall purpose
      2. Domain/industry
      3. Primary document types
      4. Organizational structure
      
      Make questions specific to observable patterns.
      """
      # LLM generates questions

[ ] Follow-up Questions (Iterations 2+):
  async def generate_followup_questions(self):
      """Targeted questions based on gaps"""
      # Analyze previous answers
      gaps = self.identify_knowledge_gaps()
      
      # Generate targeted questions
      prompt = f"""
      Current understanding:
      Purpose: {self.purpose_narrative}
      Structure: {self.structural_narrative}
      
      Knowledge gaps: {gaps}
      
      Generate 2-3 specific questions to fill gaps.
      """
[ ] Implement identify_knowledge_gaps()
[ ] Limit questions per iteration (3-5 broad, 2-3 narrow)
[ ] Test: Generate questions for test corpus

Task 2.4: Implement Discovery-Mode Scoring 🎯
Duration: 8 hours
Create src/utils/discovery_scoring.py:

**NOTE:** This is Discovery Mode scoring for Phase 01 only. 
Post-discovery phases (03+) can use factual accuracy since corpus 
stats will be established. Phase 01 avoids factual verification 
to prevent circular logic (can't verify facts before discovering 
what facts exist).

Objective Score Components:
[ ] Answer Coherence (40%)
  def calculate_coherence(answer):
      """Logical structure and clarity"""
      checks = {
          'has_subject': has_clear_subject(answer),
          'has_context': provides_context(answer),
          'uses_examples': includes_examples(answer),
          'avoids_vague': not_overly_generic(answer),
          'proper_length': 10 < len(answer.split()) < 200
      }
      return sum(checks.values()) / len(checks)

[ ] Grounding Indicators (35%)
  def calculate_grounding(answer, basic_stats):
      """References observable patterns"""
      score = 0.0
      
      # Filename patterns
      mentioned_prefixes = extract_prefixes_from_text(answer)
      if any(p in basic_stats['filename_prefixes'] for p in mentioned_prefixes):
          score += 0.25
      
      # Structural elements
      if 'section' in answer.lower() and basic_stats['structural_elements']['has_sections'] > 0:
          score += 0.25
      
      if 'table' in answer.lower() and basic_stats['structural_elements']['has_tables'] > 0:
          score += 0.25
      
      # Specific examples
      if has_specific_examples(answer):
          score += 0.25
      
      return score

[ ] Cross-Answer Consistency (25%)
  def calculate_consistency(all_answers):
      """Check for contradictions"""
      contradictions = []
      
      # Domain-Purpose alignment
      if domain_purpose_mismatch(all_answers):
          contradictions.append(('domain_purpose', 0.5))
      
      # Type-Use case alignment
      if type_usecase_mismatch(all_answers):
          contradictions.append(('type_usecase', 0.3))
      
      # Geographic consistency
      if geographic_inconsistency(all_answers):
          contradictions.append(('geographic', 0.2))
      
      penalty = sum(weight for _, weight in contradictions)
      return max(0.0, 1.0 - penalty)

Quality Score Components:
[ ] Answer Completeness (50%)
  def calculate_completeness(answer, question):
      """Thoroughness of response"""
      if question.has_multiple_parts:
          parts_answered = count_parts_answered(answer, question)
          return parts_answered / question.total_parts
      
      word_count = len(answer.split())
      if word_count < 10: return 0.3
      if word_count < 30: return 0.6
      if word_count < 50: return 0.8
      return 1.0
[ ] Answer Specificity (30%)
  def calculate_specificity(answer):
      """Detailed vs generic"""
      indicators = {
          'has_numbers': contains_numbers(answer),
          'has_examples': contains_examples(answer),
          'has_proper_nouns': contains_proper_nouns(answer),
          'has_technical_terms': contains_technical_terms(answer)
      }
      return sum(indicators.values()) / len(indicators)
[ ] LLM Confidence (20%)
  async def get_llm_confidence(answer, corpus_summary):
      """LLM self-assessment"""
      prompt = f"""
      Answer: "{answer}"
      Corpus: {corpus_summary}
      
      Rate confidence this answer reflects corpus (0.0-1.0).
      Consider: accuracy, completeness, grounding.
      Reply only with score.
      """
      return await llm_assess(prompt)
Integration:
[ ] Combine into calculate_scores() method
  async def calculate_scores(self, answers, basic_stats):
      """Calculate both scores"""
      # Objective
      coherence = self.calculate_coherence(answers)
      grounding = self.calculate_grounding(answers, basic_stats)
      consistency = self.calculate_consistency(answers)
      
      objective = (
          coherence * 0.40 +
          grounding * 0.35 +
          consistency * 0.25
      )
      
      # Quality
      completeness = self.calculate_completeness(answers)
      specificity = self.calculate_specificity(answers)
      llm_conf = await self.get_llm_confidence(answers)
      
      quality = (
          completeness * 0.50 +
          specificity * 0.30 +
          llm_conf * 0.20
      )
      
      return objective, quality
[ ] Test each component individually
[ ] Test combined scoring with sample answers

Task 2.5: Implement Adaptive Narratives 📚
Duration: 4 hours
[ ] Create src/core/narrative_manager.py
  class NarrativeManager:
      """Manages evolving purpose and structural narratives"""
      
      def __init__(self, llm_caller):
          self.llm_caller = llm_caller
          self.purpose_narrative = ""
          self.structural_narrative = ""
      
      async def update_narratives(self, new_answer, question, iteration):
          """Refine narratives with new information"""
          target_length = self.calculate_target_length(iteration)
          
          prompt = f"""
          Current Purpose Narrative: {self.purpose_narrative}
          Current Structural Narrative: {self.structural_narrative}
          
          New Q&A:
          Q: {question}
          A: {new_answer}
          
          Refine BOTH narratives to incorporate this information.
          Target length: {target_length}
          Keep narratives clear, specific, and grounded.
          """
          
          refined = await self.llm_caller.refine_narratives(prompt)
          self.purpose_narrative = refined['purpose']
          self.structural_narrative = refined['structural']
[ ] Implement calculate_target_length():
  def calculate_target_length(self, iteration):
      """Adaptive length strategy"""
      if iteration <= 2:
          return "2 sentences (~50 words)"
      elif iteration <= 5:
          return "3-4 sentences (~100 words)"
      else:
          return "5-6 sentences (~150 words)"
[ ] Implement should_expand_narrative():
  def should_expand_narrative(self, new_answer):
      """Decide if expansion warranted"""
      if introduces_new_concept(new_answer):
          return True
      if refines_understanding(new_answer):
          return True
      return False
[ ] Test: Narrative evolution across iterations

Task 2.6: Implement Progress Display 📊
Duration: 3 hours
[ ] Create progress display method:
  def display_progress(self):
      """Show session state with scores and narratives"""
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
      
      # Narratives
      print(f"\n📚 EVOLVING UNDERSTANDING:")
      print(f"\n  Purpose Narrative:")
      print(self.wrap_text(self.purpose_narrative or "[Building...]", prefix="  "))
      print(f"\n  Structural Narrative:")
      print(self.wrap_text(self.structural_narrative or "[Building...]", prefix="  "))
      print(f"\n{'='*80}\n")
[ ] Implement make_progress_bar():
  def make_progress_bar(self, score, length=10):
      """Visual progress bar"""
      filled = int(score * length)
      return f"[{'█' * filled}{'░' * (length - filled)}]"
[ ] Implement wrap_text() for narrative formatting
[ ] Test: Display with various score combinations

Task 2.7: Implement Threshold Checking 🚪
Duration: 3 hours
[ ] Create threshold check with suggestions:
  def check_threshold(self):
      """Check if ready to proceed"""
      if self.objective_score >= 0.85:
          # Met threshold
          print(f"\n✅ Objective threshold reached! ({self.objective_score:.1%})")
          print(f"   Quality score: {self.quality_score:.1%}")
          print("\nOptions:")
          print("  [c] Continue for higher quality")
          print("  [p] Proceed to next phase")
          
          choice = input("Your choice: ").lower()
          return choice == 'p'
      
      else:
          # Below threshold
          gap = 0.85 - self.objective_score
          print(f"\n⚠️  Objective score: {self.objective_score:.1%} (Threshold: 85%)")
          print(f"   Gap: {gap:.1%} remaining")
          
          # Suggest improvements
          suggestions = self.suggest_improvements()
          print(f"\n💡 Suggestions to improve score:")
          for i, suggestion in enumerate(suggestions, 1):
              print(f"   {i}. {suggestion}")
          
          print("\nOptions:")
          print("  [c] Continue with more questions")
          print("  [s] Skip to next phase (not recommended)")
          
          choice = input("Your choice: ").lower()
          return choice == 's'
[ ] Implement suggest_improvements():
  def suggest_improvements(self):
      """Analyze scores and suggest actions"""
      suggestions = []
      
      # Check individual components
      if self.coherence_score < 0.7:
          suggestions.append("Provide more complete, structured answers")
      
      if self.grounding_score < 0.7:
          suggestions.append("Reference specific document names, patterns, or content you observe")
      
      if self.consistency_score < 0.7:
          suggestions.append("Review previous answers for potential contradictions")
      
      if not suggestions:
          suggestions.append("Answer remaining questions to improve understanding")
      
      return suggestions
[ ] Test: Threshold behavior at various score levels

Task 2.8: Integrate with Phase 01 🔌
Duration: 4 hours
[ ] Update phase_01_interactive_engagement.py:
  async def run_interactive_engagement(...):
      # Load basic stats
      basic_stats = state_manager.load_checkpoint("basic_corpus_stats")
      
      # Create session
      session = InteractiveSession(
          documents=documents,
          llm_caller=analyzer,
          basic_stats=basic_stats
      )
      
      # Run interactive session
      corpus_knowledge = await session.run_session()
      
      # Save results
      state_manager.save_checkpoint("corpus_knowledge", corpus_knowledge)
      state_manager.save_checkpoint("purpose_narrative", session.purpose_narrative)
      state_manager.save_checkpoint("structural_narrative", session.structural_narrative)
      state_manager.save_checkpoint("objective_score", session.objective_score)
      state_manager.save_checkpoint("quality_score", session.quality_score)
[ ] Remove old iteration logic
[ ] Update metrics tracking
[ ] Test: Full Phase 01 run with interactive session

Task 2.9: Testing Interactive Session 🧪
Duration: 4 hours
[ ] Test 1: Single iteration
[ ] Answer 3 questions
[ ] Verify scores calculated
[ ] Check narrative updates
[ ] Test 2: Multiple iterations
[ ] Run 3 iterations
[ ] Verify questions evolve (broad → narrow)
[ ] Check score progression
[ ] Test 3: Threshold behavior
[ ] Answer until 85% reached
[ ] Verify exit prompt
[ ] Test both continue and proceed
[ ] Test 4: Below threshold
[ ] Keep score below 85%
[ ] Verify suggestions display
[ ] Test skip option
[ ] Test 5: Max iterations
[ ] Run until max_iterations
[ ] Verify graceful exit
Success Criteria:
✅ Interactive loop functional
✅ Scoring works correctly
✅ Narratives update properly
✅ Threshold logic sound
✅ User experience smooth

🚪 PHASE 3: USER PROMPTS & GATEKEEPING
Duration: 3 days | Risk: Low
GOAL: Add user decision points at key transitions
Task 3.1: Phase 00 → 01 Prompt 💬
Duration: 2 hours
[ ] Add prompt at end of Phase 00:
  # In run_pipeline.py after Phase 00 completes
  
  if not args.non_interactive:
      print(f"\n{'='*80}")
      print("📋 INTERACTIVE ENGAGEMENT")
      print(f"{'='*80}")
      print("\nWould you like to clarify the corpus purpose with an LLM assistant?")
      print("\n✅ Benefits:")
      print("  • Improves schema discovery accuracy")
      print("  • Generates targeted questions")
      print("  • Interactive session with real-time feedback")
      print("  • Builds understanding progressively")
      print("\n⏭️  Skip:")
      print("  • Uses default assumptions")
      print("  • Faster but less optimized")
      print(f"{'='*80}")
      
      response = input("\nRun interactive engagement? [Y/n]: ").strip().lower()
      
      if response == 'n':
          print("\n⏭️  Skipping interactive engagement. Using defaults.")
          # Create default corpus_knowledge
          default_knowledge = create_default_corpus_knowledge()
          state_manager.save_checkpoint("corpus_knowledge", default_knowledge)
          state_manager.save_checkpoint("purpose_narrative", "")
          state_manager.save_checkpoint("structural_narrative", "")
          state_manager.mark_phase_completed("01_interactive_engagement", {
              'skipped': True,
              'reason': 'user_skip'
          })
          # Continue to Phase 02
      else:
          # Run Phase 01 normally
[ ] Implement create_default_corpus_knowledge():
  def create_default_corpus_knowledge():
      """Default corpus understanding when skipped"""
      return CorpusKnowledge(
          corpus_purpose="General business document management",
          domain="Unknown",
          understanding_confidence=0.5
      )
[ ] Test: Both skip and run paths

Task 3.2: Phase 08 → 09 Prompt 💬
Duration: 2 hours
[ ] Add prompt after Phase 08:
  # After Phase 08 (Generate Reports)
  
  if not args.non_interactive:
      print(f"\n{'='*80}")
      print("⚔️  CONFLICT DETECTION")
      print(f"{'='*80}")
      print("\nRun conflict detection phase?")
      print("\n⚠️  Warning:")
      print("  • Can be slow (~30-60 min for 1500 documents)")
      print("  • CPU and LLM intensive")
      print("\n✅ Detects:")
      print("  • Contradictory requirements")
      print("  • Broken cross-references")
      print("  • Data inconsistencies")
      print(f"{'='*80}")
      
      response = input("\nProceed with conflict detection? [Y/n]: ").strip().lower()
      
      if response == 'n':
          print("\n⏭️  Skipping conflict detection.")
          state_manager.mark_phase_completed("09_conflict_detection", {
              'skipped': True,
              'reason': 'user_skip'
          })
          return  # Exit pipeline
      else:
          # Run Phase 09
[ ] Test: Both skip and run paths

Task 3.3: Non-Interactive Mode 🤖
Duration: 3 hours
[ ] Add --non-interactive flag to argparse:
  parser.add_argument(
      "--non-interactive",
      action="store_true",
      help="Run in non-interactive mode (no prompts)"
  )
[ ] Add behavior options:
  parser.add_argument(
      "--interactive-engagement",
      choices=['auto', 'skip', 'use-file'],
      default='auto',
      help="Interactive engagement behavior in non-interactive mode"
  )
  
  parser.add_argument(
      "--conflict-detection",
      choices=['auto', 'skip'],
      default='auto',
      help="Conflict detection behavior in non-interactive mode"
  )
[ ] Implement logic:
  if args.non_interactive:
      if args.interactive_engagement == 'skip':
          # Skip Phase 01
      elif args.interactive_engagement == 'use-file':
          # Load from clarifications file
      else:  # auto
          # Run Phase 01 with defaults
      
      if args.conflict_detection == 'skip':
          # Skip Phase 09
      else:  # auto
          # Run Phase 09
[ ] Test: Various non-interactive configurations


⚠️ PHASE 4: INVALIDATION WARNINGS
Duration: 2 days | Risk: Low
GOAL: Warn users about stale data when re-running phases
Task 4.1: Define Dependency Tree 🌳
Duration: 1 hour
[ ] Create src/utils/phase_dependencies.py:
  PHASE_DEPENDENCIES = {
      '00': [],
      '01': ['00'],
      '02': ['00', '01'],
      '03': ['00', '01', '02'],
      '04': ['00', '01', '02', '03'],
      '05': ['00', '01', '02', '03', '04'],
      '06': ['00', '01', '02', '03', '04', '05'],  # Needs artifacts for complete metadata
      '07': ['00', '01', '02', '03', '04'],        # Graph can build from enriched docs
      '08': ['00', '01', '02', '03', '04', '05', '06', '07'],
      '09': ['00', '01', '02', '03', '04', '05', '06', '07', '08'],
  }
  
  def get_downstream_phases(phase_num):
      """Get all phases that depend on this phase"""
      downstream = []
      for phase, deps in PHASE_DEPENDENCIES.items():
          if phase_num in deps:
              downstream.append(phase)
      return downstream
[ ] Test: Dependency tree correctness

Task 4.2: Implement Stale Data Warning 📢
Duration: 3 hours
[ ] Add warning function:
  def check_stale_data(phase_num, state_manager):
      """Warn about invalidated downstream phases"""
      downstream = get_downstream_phases(phase_num)
      completed_downstream = [
          p for p in downstream 
          if state_manager.is_phase_completed(p)
      ]
      
      if completed_downstream:
          print(f"\n{'='*80}")
          print("⚠️  STALE DATA WARNING")
          print(f"{'='*80}")
          print(f"Re-running Phase {phase_num} will invalidate these completed phases:")
          for phase in sorted(completed_downstream):
              phase_name = PHASE_NAMES[phase]
              print(f"   • Phase {phase}: {phase_name}")
          print("\nThese phases will need to be re-run for data consistency.")
          print(f"{'='*80}")
          
          response = input("\nContinue? [y/N]: ").strip().lower()
          if response != 'y':
              print("\nAborting. No changes made.")
              sys.exit(0)
          
          # Invalidate downstream checkpoints
          for phase in completed_downstream:
              state_manager.invalidate_phase(phase)
[ ] Add to orchestrator before phase execution:
  # In run_single_phase()
  if force and state_manager.is_phase_completed(phase_num):
      check_stale_data(phase_num, state_manager)

[ ] Implement invalidate_phase() in state_manager:
  def invalidate_phase(self, phase_num):
      """Mark phase as incomplete and delete checkpoint"""
      # Remove from completed phases
      # Delete checkpoint file
      # Log invalidation
[ ] Test: Re-run Phase 02, verify warning for phases 03-09


📊 PHASE 5: PROGRESS TRACKING
Duration: 2 days | Risk: Low
GOAL: Rich progress bars for long-running phases
Task 5.1: Create Progress Tracker 📈
Duration: 2 hours
[ ] Create src/utils/progress_tracker.py:
  class ProgressTracker:
      """Rich progress display for phases"""
      
      def __init__(self, total, description="Processing"):
          self.total = total
          self.current = 0
          self.description = description
          self.start_time = time.time()
          self.cost = 0.0
      
      def update(self, increment=1, cost_delta=0.0):
          """Update progress"""
          self.current += increment
          self.cost += cost_delta
          self.display()
      
      def display(self):
          """Display rich progress bar"""
          if self.total == 0:
              return
          
          percent = self.current / self.total
          elapsed = time.time() - self.start_time
          
          if self.current > 0:
              avg_time = elapsed / self.current
              remaining = avg_time * (self.total - self.current)
          else:
              remaining = 0
          
          # Progress bar
          bar_length = 20
          filled = int(percent * bar_length)
          bar = '█' * filled + '░' * (bar_length - filled)
          
          # Display
          print(f"\r[{bar}] {percent:.0%} | "
                f"{self.description} {self.current}/{self.total} | "
                f"Est: {remaining/60:.0f} min | "
                f"Cost: ${self.cost:.2f}", 
                end='', flush=True)
      
      def complete(self):
          """Mark as complete"""
          self.display()
          print()  # New line
[ ] Test: Progress display with various values

Task 5.2: Integrate with Phase 04 🔗
Duration: 2 hours
[ ] Add to Phase 04 (LLM Enrichment):
  # In run_llm_enrichment()
  
  progress = ProgressTracker(
      total=total_batches,
      description="Enriching batches"
  )
  
  for batch_num, batch in enumerate(batches, 1):
      # Process batch
      result = await process_batch(batch)
      
      # Update progress
      cost_delta = calculate_batch_cost(result)
      progress.update(increment=1, cost_delta=cost_delta)
  
  progress.complete()
[ ] Test: Phase 04 with progress display

Task 5.3: Integrate with Phase 06 🔗
Duration: 2 hours
[ ] Add to Phase 06 (Vector Population):
  progress = ProgressTracker(
      total=len(documents),
      description="Generating embeddings"
  )
  
  for doc in documents:
      # Generate embeddings
      await generate_and_store(doc)
      progress.update(increment=1)
  
  progress.complete()
[ ] Test: Phase 06 with progress display

Task 5.4: Integrate with Phase 09 🔗
Duration: 2 hours
[ ] Add to Phase 09 (Conflict Detection):
  progress = ProgressTracker(
      total=total_comparisons,
      description="Detecting conflicts"
  )
  
  for comparison in comparisons:
      conflicts = detect_conflicts(comparison)
      progress.update(increment=1)
  
  progress.complete()
[ ] Test: Phase 09 with progress display


📚 PHASE 6: NARRATIVE INGESTION TO VDB
Duration: 2 days | Risk: Low
GOAL: Ingest narratives as meta-documents for RAG
Task 6.1: Create Meta-Document Structure 📄
Duration: 2 hours
[ ] Add to Phase 06:
  async def ingest_narratives_to_vdb(purpose_narrative, structural_narrative, 
                                      objective_score, quality_score, vector_service):
      """Ingest narratives as special meta-documents"""
      
      # Purpose meta-document
      meta_purpose = {
          'id': 'CORPUS_META_PURPOSE',
          'content': purpose_narrative,
          'metadata': {
              'document_type': 'Meta-Document',
              'meta_type': 'Purpose Statement',
              'source': 'interactive_engagement',
              'objective_score': objective_score,
              'quality_score': quality_score,
              'is_meta': True
          }
      }
      
      # Structural meta-document
      meta_structural = {
          'id': 'CORPUS_META_STRUCTURE',
          'content': structural_narrative,
          'metadata': {
              'document_type': 'Meta-Document',
              'meta_type': 'Structural Description',
              'source': 'interactive_engagement',
              'objective_score': objective_score,
              'quality_score': quality_score,
              'is_meta': True
          }
      }
      
      return [meta_purpose, meta_structural]

[ ] NOTE: Narratives should include both objective_score and quality_score
    for additional confidence metadata when ingesting to VDB.
[ ] Test: Meta-document creation

Task 6.2: Integrate with Phase 06 🔗
Duration: 3 hours
[ ] Modify Phase 06 to ingest narratives:
  # After loading narratives from checkpoint
  purpose_narrative = state_manager.load_checkpoint("purpose_narrative")
  structural_narrative = state_manager.load_checkpoint("structural_narrative")
  objective_score = state_manager.load_checkpoint("objective_score")
  quality_score = state_manager.load_checkpoint("quality_score")
  
  if purpose_narrative and structural_narrative:
      print("\nIngesting corpus narratives as meta-documents...")
      meta_docs = await ingest_narratives_to_vdb(
          purpose_narrative,
          structural_narrative,
          objective_score,
          quality_score,
          vector_service
      )
      
      # Process like regular documents (chunk + embed)
      for meta_doc in meta_docs:
          chunks = chunker.chunk_document(meta_doc['content'], meta_doc['id'])
          embeddings = await vector_service.generate_embeddings_batch(chunks)
          await vector_service.insert_pgpt_embeddings_batch(...)
      
      print(f"  ✓ Ingested {len(meta_docs)} meta-documents")
[ ] Update statistics to include meta-documents
[ ] Test: Narrative ingestion in Phase 06

Task 6.3: Query Testing 🔍
Duration: 2 hours
[ ] Create test script scripts/test_narrative_retrieval.py:
  async def test_narrative_queries():
      """Test meta-document retrieval"""
      
      # Test 1: High-level query
      results = await vector_service.search_pgpt_embeddings(
          query="What is this document collection used for?",
          limit=5
      )
      # Should retrieve CORPUS_META_PURPOSE first
      
      # Test 2: Structural query
      results = await vector_service.search_pgpt_embeddings(
          query="How are documents organized?",
          limit=5
      )
      # Should retrieve CORPUS_META_STRUCTURE first
[ ] Run tests and verify meta-documents rank high
[ ] Test: Various query types


📖 PHASE 7: DOCUMENTATION & MIGRATION
Duration: 2 days | Risk: Low
GOAL: Document changes and provide migration guidance
Task 7.1: Update Documentation 📝
Duration: 4 hours
[ ] Update README.md:
[ ] New phase order
[ ] Interactive Session Pattern description
[ ] Two-tiered scoring explanation
[ ] Non-interactive mode usage
[ ] Create Docs/INTERACTIVE_SESSION_GUIDE.md:
[ ] How it works
[ ] Scoring mechanics
[ ] Best practices for answers
[ ] Troubleshooting
[ ] Create Docs/MIGRATION_GUIDE_V2.md:
[ ] Breaking changes
[ ] Checkpoint format changes
[ ] How to migrate
[ ] What to expect
[ ] Update Docs/PHASE_DESCRIPTIONS.md:
[ ] New phase numbers
[ ] Updated flow diagrams
[ ] Dependency tree

Task 7.2: Create Migration Script 🔧
Duration: 2 hours
[ ] Create scripts/migrate_v1_to_v2.py:
  """
  Migration script for v1 → v2
  Handles checkpoint renaming and phase number updates
  """
  
  def migrate_checkpoints(output_dir):
      """Migrate old checkpoints to new format"""
      migrations = {
          'documents': '00_completed_checkpoint',
          'engagement': '01_completed_checkpoint',
          'schema': '02_completed_checkpoint',
          # ... etc
      }
      
      for old_name, new_name in migrations.items():
          old_path = output_dir / '.checkpoints' / old_name
          new_path = output_dir / '.checkpoints' / new_name
          
          if old_path.exists():
              shutil.copy(old_path, new_path)
              print(f"✓ Migrated {old_name} → {new_name}")
[ ] Add safety checks and backups
[ ] Test: Migration with v1 checkpoints

Task 7.3: Update Help Text 💬
Duration: 1 hour
[ ] Update all --help output:
[ ] Phase descriptions
[ ] Example commands
[ ] New flags
[ ] Update error messages with new phase numbers
[ ] Test: Help text accuracy


🧪 PHASE 8: COMPREHENSIVE TESTING
Duration: 3 days | Risk: Medium
GOAL: Validate entire refactored system
Task 8.1: Unit Tests 🔬
Duration: 4 hours
[ ] Test discovery scoring components
[ ] Test narrative management
[ ] Test interactive session logic
[ ] Test progress tracker
[ ] Test phase dependencies
Coverage target: 80%

Task 8.2: Integration Tests 🔗
Duration: 6 hours
[ ] Test 1: Fresh run (00 → 09)
[ ] All phases execute in order
[ ] Checkpoints created correctly
[ ] Narratives persist through pipeline
[ ] Meta-documents in VDB
[ ] Test 2: Interactive session
[ ] Questions generate correctly
[ ] Scores calculate accurately
[ ] Narratives evolve
[ ] Threshold behavior correct
[ ] Test 3: Skip paths
[ ] Skip Phase 01 (interactive)
[ ] Skip Phase 09 (conflicts)
[ ] Verify defaults used
[ ] Test 4: Resumption
[ ] Stop at Phase 05
[ ] Resume
[ ] Phases 00-05 skipped
[ ] Phases 06-09 execute
[ ] Test 5: Re-run with invalidation
[ ] Complete pipeline
[ ] Re-run Phase 02
[ ] Verify warning displays
[ ] Verify downstream invalidated
[ ] Test 6: Non-interactive mode
[ ] Run with --non-interactive
[ ] Verify no prompts
[ ] Verify completion

Task 8.3: Performance Testing ⚡
Duration: 2 hours
[ ] Test corpus sizes:
[ ] Small (50 docs)
[ ] Medium (500 docs)
[ ] Large (1500 docs)
[ ] Measure:
[ ] Phase execution times
[ ] Memory usage
[ ] Scoring overhead
[ ] Verify:
[ ] No performance degradation
[ ] Progress bars accurate
[ ] Cost tracking correct

Task 8.4: User Experience Testing 👤
Duration: 4 hours
[ ] Test with fresh eyes:
[ ] Run pipeline as new user
[ ] Follow prompts
[ ] Provide various answer types
[ ] Evaluate:
[ ] Clarity of prompts
[ ] Helpfulness of suggestions
[ ] Narrative quality
[ ] Overall flow
[ ] Gather feedback and iterate


🎯 PHASE 9: FINAL VALIDATION & DEPLOYMENT
Duration: 2 days | Risk: Low
Task 9.1: Final QA Checklist ✅
[ ] All unit tests pass
[ ] All integration tests pass
[ ] Documentation complete and accurate
[ ] No linter errors
[ ] No breaking changes undocumented
[ ] Migration guide clear
[ ] Help text updated
[ ] Example runs successful
[ ] Performance acceptable
[ ] User experience smooth

Task 9.2: Create Release Notes 📰
Duration: 2 hours
[ ] Create CHANGELOG.md entry:
  ## v2.0.0 - Interactive Session Pattern
  
  ### Major Changes
  - **Phase Renumbering**: Phases now execute in logical order
  - **Interactive Session Pattern**: Real-time Q&A with scoring
  - **Adaptive Narratives**: Evolving corpus understanding
  - **Discovery-Mode Scoring**: Eliminates circular logic
  - **Meta-Documents**: Narratives ingested into VDB
  
  ### Breaking Changes
  - Checkpoint format changed
  - Phase numbers renumbered
  - See MIGRATION_GUIDE_V2.md
  
  ### New Features
  - Two-tiered scoring (Objective + Quality)
  - Real-time feedback in interactive session
  - Rich progress bars
  - User prompts at decision points
  - Stale data warnings
  - Non-interactive mode
  
  ### Migration
  - Run `scripts/migrate_v1_to_v2.py` for existing projects
  - Or start fresh with `--force`
[ ] Document known limitations
[ ] Add upgrade instructions

Task 9.3: Deployment 🚀
Duration: 2 hours
[ ] Merge feature branch to main
[ ] Tag release: v2.0.0
[ ] Update production config
[ ] Monitor first runs
[ ] Address any immediate issues

📊 SUCCESS CRITERIA
Functional Requirements:
✅ All 10 phases execute in correct order
✅ Interactive session runs smoothly
✅ Scoring calculates accurately
✅ Narratives evolve appropriately
✅ Threshold logic works correctly
✅ Meta-documents ingest successfully
✅ Prompts display at right times
✅ Warnings trigger appropriately
✅ Progress bars show accurate info
✅ Non-interactive mode functions

Quality Requirements:
✅ Code coverage ≥ 80%
✅ No critical bugs
✅ Performance comparable to v1
✅ Documentation complete
✅ Migration path clear
✅ User experience excellent

Technical Requirements:
✅ Backward compatible where possible
✅ Breaking changes documented
✅ State management robust
✅ Error handling comprehensive
✅ Logging informative

🚨 RISK MITIGATION
High-Risk Areas:
Interactive Session Scoring
Risk: Scoring logic complex, may have bugs
Mitigation: Extensive unit tests, incremental implementation
Checkpoint Migration
Risk: Data loss during migration
Mitigation: Backup script, migration tool, clear warnings
Narrative Quality
Risk: LLM-generated narratives may be poor
Mitigation: Prompt engineering, iteration limits, user review
Performance Regression
Risk: New features slow down pipeline
Mitigation: Performance testing, profiling, optimization

Rollback Plan:
If critical issues arise:
Revert to v1 branch
Document issues
Fix in feature branch
Re-test before redeployment

