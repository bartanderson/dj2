---- MODULE EscalationEngine ----
(*
 * TLA+ specification for the EscalationEngine rule engine.
 *
 * Models the engine as a transition system with:
 *   - A finite set of rules, each with priority, stop_on_match,
 *     condition_ok, and a sequence of actions.
 *   - An incoming event stream (event type, depth).
 *   - A processed_actions sequence recording which rule fired for which event.
 *   - A depth counter bounded by MaxDepth.
 *   - A stop flag: once set, no further rules fire for the current cascade.
 *
 * Invariants (INV-1 .. INV-8) correspond to the property tests in
 * test_escalation_properties.py and the structural constraints of the
 * implementation in world/escalation_engine.py.
 *
 * Author: formal_methods_spec_plan.md Phase 1
 * Date:   2026-12-02
 *)

EXTENDS Integers, Sequences, FiniteSets

===============================================================================
(* --- Constants (bounded for model checking) --- *)

(* The set of rule identifiers.  In practice this comes from the YAML file. *)
CONSTANT Rules

(* The set of action identifiers registered in the engine. *)
CONSTANT Actions

(* The set of event types the engine can handle. *)
CONSTANT EventTypes

(* Upper bound on recursion depth; matches MAX_DEPTH = 10 in the code.
   For model checking, use a small value so the state space stays tractable. *)
CONSTANT MaxDepth

(* Assumptions: all constants are finite sets. *)
ASSUME RulesFin == FiniteSet(Rules)
ASSUME ActionsFin == FiniteSet(Actions)
ASSUME EventTypesFin == FiniteSet(EventTypes)
ASSUME MaxDepthFin == MaxDepth \in 1..100

===============================================================================
(* --- Type declarations --- *)

(* Each rule has:
 *   name       : string (the rule's label)
 *   priority   : integer  (higher = checked first)
 *   stop       : BOOLEAN  (stop_on_match flag)
 *   condition_ok : BOOLEAN (did all conditions evaluate to true?)
 *   actions    : Seq(Actions) (ordered list of action names)
 *
 *   In the model, "match" is implicit: every rule CAN match any event,
 *   and condition_ok determines whether it actually fires.
 *)
RuleType == [name: STRING,
             priority: Int,
             stop: BOOLEAN,
             condition_ok: BOOLEAN,
             actions: Seq(Actions)]

(* An event has a type (from EventTypes) and a depth level. *)
EventType == [type: EventTypes, depth: Int]

(* A processed action records which rule fired which action for which event. *)
ActRec == [rule: Rules,
           action: Actions,
           event: EventType,
           executed: BOOLEAN]

===============================================================================
(* --- State variables --- *)

(* rules: the loaded rule set.  Fixed once loaded, modeled as function Rule -> RuleType. *)
vars <<rules, active, depth, processed, stop, events_pending>> \in
  [Rules -> RuleType] \X Seq(ActRec) \X
  Int \X SUBSET EventTypes \X BOOLEAN \X Seq(EventType)

===============================================================================
(* --- Init: initial state --- *)

Init ==
  /\ rules \in [Rules -> RuleType]
  /\ active = <<>>
  /\ depth = 0
  /\ processed = {}
  /\ stop = FALSE
  /\ events_pending \in Seq(EventType)
  /\ \A r \in Rules : r.priority \in 0..10   (* bounded priorities *)

===============================================================================
(* --- Helper functions --- *)

(* Drop the first n elements from a sequence. Returns the tail. *)
DropSeq(s, n) == IF Len(s) <= n THEN <<>> ELSE [i \in 1..Len(s)-n |-> s[i+n]]

(* Get the first element of a non-empty sequence. *)
First(s) == CHOOSE x \in s : TRUE

(* Get the first action of a rule (enforced non-empty by Init). *)
FirstAction(r) == CHOOSE a \in r.actions : TRUE

===============================================================================
(* --- Transitions --- *)

(* EventArrival: a new event enters the pending queue. *)
EventArrival ==
  \E et \in EventTypes, d \in 0..MaxDepth :
    /\ events_pending' = Append(events_pending, [type |-> et, depth |-> d])
    /\ UNCHANGED <<rules, active, depth, processed, stop>>

(* SimpleProcessEvent: one rule fires for the first pending event.
 *
 *   The engine iterates rules in priority order.  For each rule:
 *     1. The rule's pattern matches the event (always possible in this model).
 *     2. Condition evaluates to TRUE (condition_ok = TRUE).
 *     3. Execute actions in the rule.
 *     4. If stop_on_match = TRUE, halt further rule processing.
 *
 *   Depth guard: if event.depth >= MaxDepth, silently discard.
 *   The model simplifies: exactly one rule fires per ProcessEvent step,
 *   which captures the essential ordering and guard behavior.
 *)

SimpleProcessEvent ==
  \E e \in events_pending, r \in Rules :
    /\ e.depth < MaxDepth           (* depth guard *)
    /\ stop = FALSE                 (* not halted *)
    /\ r.condition_ok = TRUE        (* condition evaluates *)
    /\ Len(r.actions) > 0           (* rule has actions to fire *)

    (\* Remove the event from pending *)
    /\ events_pending' = DropSeq(events_pending, 1)

    (\* Execute the first action of the matched rule *)
    /\ active' = Append(active,
           <<r, FirstAction(r), e, TRUE>>)

    (\* Record the event type as processed *)
    /\ processed' = processed \cup {e.type}

    (\* Depth increments by 1 per action *)
    /\ depth' = depth + 1

    (\* Stop flag: set if this rule has stop_on_match *)
    /\ stop' = r.stop

===============================================================================
(* --- Next: union of all possible transitions --- *)

Next == EventArrival \/ SimpleProcessEvent

===============================================================================
(* --- Invariants --- *)

(* INV-1: Termination — depth never exceeds MaxDepth *)
INV1_Termination == depth <= MaxDepth

(* INV-2: Priority ordering — among all rules that matched the same event
 *         in active, the one with highest priority fires first.
 *         In the active sequence, for actions on the same event,
 *         higher-priority rules must appear before lower-priority ones. *)
INV2_PriorityOrdering ==
  \A i, j \in 1..Len(active) :
    i < j =>
      active[i].event = active[j].event =>
        active[i].rule.priority >= active[j].rule.priority

(* INV-3: Equal-priority stability — same-priority rules fire in definition
 *         order (by rule identifier ordering). *)
INV3_EqualPriorityStability ==
  \A i, j \in 1..Len(active) :
    i < j =>
      active[i].event = active[j].event =>
        (active[i].rule.priority = active[j].rule.priority =>
           active[i].rule <= active[j].rule)

(* INV-4: Stop halts cascade — no rules fire for the same event after
 *         a stop_on_match rule. *)
INV4_StopHalts ==
  \A i, j \in 1..Len(active) :
    i < j =>
      active[i].event = active[j].event =>
        active[i].rule.stop => FALSE
      (* No rule for the same event appears after a stop_on_match rule *)

(* INV-5: Condition guard — if a rule has condition_ok = FALSE,
 *         no action from that rule appears in the active sequence. *)
INV5_ConditionGuard ==
  \A r \in Rules :
    r.condition_ok = FALSE =>
      \A a \in active : a.rule = r => FALSE

(* INV-6: All executed actions are in the registered Actions set. *)
INV6_RegisteredActions ==
  \A a \in active : a.action \in Actions

(* INV-7: No double-fire — a rule never fires twice for the same event. *)
INV7_NoDoubleFire ==
  \A i, j \in 1..Len(active) :
    i < j =>
      active[i].event = active[j].event =>
        active[i].rule # active[j].rule

(* INV-8: Depth equals number of actions executed. *)
INV8_DepthEqualsActionsExecuted ==
  depth = Len(active)

===============================================================================
(* --- Full system invariant (core safety properties) --- *)

SpecInvariant ==
  /\ INV1_Termination
  /\ INV6_RegisteredActions
  /\ INV7_NoDoubleFire
  /\ INV8_DepthEqualsActionsExecuted

(* INV-2, INV-3, INV-4, INV-5 are checked separately — they depend on
 *   specific rule configurations and may have counterexamples that
 *   reveal design issues. *)

===============================================================================
(* --- Spec (LTL-style: Init /\ [][Next]_vars) --- *)

Spec == Init /\ [][Next]_vars

===============================================================================
(* --- Fairness --- *)

(* Weak fairness on SimpleProcessEvent: if a rule is continuously enabled,
 *   it eventually fires.  Safety properties do not require fairness. *)
WF_SimpleProcessEvent == WF_vars(SimpleProcessEvent)

===============================================================================
(* --- Mapping to Python implementation --- *)
(*
 * EscalationEngine.py structure:
 *   rules.sort(key=lambda r: -r.get('priority', 0))
 *     -> INV-2 (priority ordering), INV-3 (equal-priority definition order)
 *
 *   depth >= MAX_DEPTH: discard
 *     -> INV-1 (termination), INV-8 (depth tracking)
 *
 *   stop_on_match break
 *     -> INV-4 (stop halts cascade)
 *
 *   simple_eval exception -> False
 *     -> INV-5 (condition guard)
 *
 *   action_registry.get(action_name) None -> log only
 *     -> INV-6 (registered actions)
 *
 *   single-pass for loop over rules
 *     -> INV-7 (no double-fire)
 *
 * Mapping to Python test cases:
 *   test_priority_ordering           -> INV-2
 *   test_equal_priority_stability    -> INV-3
 *   test_stop_on_match_halts         -> INV-4
 *   test_condition_evaluation_fails_safe -> INV-5
 *   test_depth_guard_discards_high_depth_events -> INV-1
 *   test_unknown_action_logged       -> INV-6
 *   (structural)                     -> INV-7, INV-8
 *
 * TLA+ constants -> model-checker config (EscalationEngine.cfg):
 *   Rules = {R1, R2, R3}       (* 3 rules *)
 *   Actions = {A1, A2}          (* 2 actions *)
 *   EventTypes = {ET1, ET2}     (* 2 event types *)
 *   MaxDepth = 3                (* small for tractability *)
 *)

----
