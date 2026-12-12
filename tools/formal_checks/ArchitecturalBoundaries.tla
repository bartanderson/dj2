---- MODULE ArchitecturalBoundaries ----
EXTENDS Integers, FiniteSets, Sequences

CONSTANTS Systems, MutatingSystems, ReadOnlySystems

VARIABLES state, authority_violations

vars == <<state, authority_violations>>

(* State represents which system has authority to perform operations *)
SystemState == [current_authority: Systems, mutations_allowed: BOOLEAN]

Init ==
  /\ state = [s \in Systems |-> [current_authority |-> s, mutations_allowed |-> (s \in MutatingSystems)]]
  /\ authority_violations = <<>>

(* Attempt to mutate state - only mutating systems should be allowed *)
AttemptMutation(system) ==
  /\ state[system].mutations_allowed
  /\ state' = [state EXCEPT ![system].mutations_allowed = FALSE]
  /\ UNCHANGED authority_violations

(* Attempt to mutate state without authority - this should be a violation *)
AttemptMutationViolation(system) ==
  /\ ~state[system].mutations_allowed
  /\ authority_violations' = Append(authority_violations, [system |-> system, violation |-> "unauthorized_mutation"])
  /\ UNCHANGED state

Next == 
  /\ \E s \in Systems : AttemptMutation(s) \/ AttemptMutationViolation(s)

(* Invariant: No unauthorized mutations should occur *)
NoUnauthorizedMutations == 
  \A i \in 1..Len(authority_violations) : 
    authority_violations[i].system \in MutatingSystems

(* Invariant: Only mutating systems can have mutations_allowed = TRUE *)
MutationsOnlyForMutatingSystems ==
  \A s \in Systems : 
    state[s].mutations_allowed => s \in MutatingSystems

Spec == Init /\ [][Next]_vars

====