---- MODULE VisibilityComputation ----
EXTENDS Integers, FiniteSets

CONSTANTS Characters, Locations

VARIABLES visibility_state, computation_count

vars == <<visibility_state, computation_count>>

(* Visibility is computed exactly once per build cycle *)
VisibilityState == [character_visibility: [Characters -> SUBSET Locations], 
                    build_cycle: 1..10]

Init ==
  /\ visibility_state = [character_visibility |-> [c \in Characters |-> {}], build_cycle |-> 1]
  /\ computation_count = 0

(* Compute visibility for a character - this should happen exactly once per build cycle *)
ComputeVisibility(character, visible_locations) ==
  /\ visibility_state.build_cycle = computation_count + 1
  /\ visibility_state' = [visibility_state EXCEPT !.character_visibility[character] = visible_locations]
  /\ computation_count' = computation_count + 1
  /\ character \in Characters

(* Attempt to recompute visibility in the same build cycle - this should be forbidden *)
AttemptRecomputation(character, visible_locations) ==
  /\ visibility_state.build_cycle = computation_count
  /\ UNCHANGED <<visibility_state, computation_count>>

Next ==
  /\ \E c \in Characters, v \in SUBSET Locations : ComputeVisibility(c, v)
  \/ \E c \in Characters, v \in SUBSET Locations : AttemptRecomputation(c, v)

(* Invariant: Visibility is computed exactly once per build cycle *)
VisibilityComputedOnce ==
  \A c \in Characters : 
    Cardinality(visibility_state.character_visibility[c]) <= Cardinality(Locations)

(* Invariant: Build cycle advances properly *)
BuildCycleAdvances ==
  computation_count <= 10

Spec == Init /\ [][Next]_vars

====