---- MODULE EscalationEngineSimple ----
EXTENDS Integers, FiniteSets, Sequences

CONSTANTS Rules, Actions, EventTypes, MaxDepth

VARIABLES active, depth, stop

vars == <<active, depth, stop>>

(* Simplified types using only enumerable constructs *)
ActiveRecord == [rule: Rules, action: Actions, executed: BOOLEAN]

Init ==
  /\ active = <<>>
  /\ depth = 0
  /\ stop = FALSE

(* Simplified transition - just increment depth and add to active *)
ProcessEvent ==
  /\ depth < MaxDepth
  /\ active' = Append(active, [rule |-> CHOOSE r \in Rules : TRUE,
                             action |-> CHOOSE a \in Actions : TRUE,
                             executed |-> TRUE])
  /\ depth' = depth + 1
  /\ stop' = FALSE

(* Stop transition - allows the system to terminate *)
StopProcess ==
  /\ depth = MaxDepth
  /\ stop' = TRUE
  /\ UNCHANGED <<active, depth>>

Next == ProcessEvent \/ StopProcess

(* Simple invariants *)
INV1_Termination == depth <= MaxDepth
INV2_NoStopAfterDepth == stop => depth = MaxDepth

Spec == Init /\ [][Next]_vars

====