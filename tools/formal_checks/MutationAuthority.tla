---- MODULE MutationAuthority ----
EXTENDS Integers, FiniteSets

CONSTANTS Systems, MutatingSystems

VARIABLES world_state, mutation_authority

vars == <<world_state, mutation_authority>>

(* WorldState is the canonical simulation truth *)
WorldStateType == [entities: SUBSET {"player", "npc1", "npc2"}, 
                   locations: SUBSET {"tavern", "forest", "cave"}]

Init ==
  /\ world_state = [entities |-> {"player"}, locations |-> {"tavern"}]
  /\ mutation_authority = [s \in Systems |-> (s \in MutatingSystems)]

(* Only mutating systems can change world state *)
MutateWorldState(system, new_entities, new_locations) ==
  /\ mutation_authority[system]
  /\ world_state' = [entities |-> new_entities, locations |-> new_locations]
  /\ UNCHANGED mutation_authority

(* Non-mutating systems cannot change world state *)
AttemptMutationViolation(system, new_entities, new_locations) ==
  /\ ~mutation_authority[system]
  /\ UNCHANGED <<world_state, mutation_authority>>

Next == 
  /\ \E s \in Systems : 
     /\ MutateWorldState(s, world_state.entities \cup {"npc1"}, world_state.locations)
     \/ AttemptMutationViolation(s, world_state.entities, world_state.locations)

(* Invariant: Only mutating systems have mutation authority *)
MutationAuthorityCorrect ==
  \A s \in Systems : mutation_authority[s] => s \in MutatingSystems

(* Invariant: Non-mutating systems cannot have mutation authority *)
NonMutatingSystemsNoAuthority ==
  \A s \in Systems : s \notin MutatingSystems => ~mutation_authority[s]

Spec == Init /\ [][Next]_vars

====