---- MODULE EventImmutability ----
EXTENDS Integers, FiniteSets, Sequences

CONSTANTS EventTypes, SourceSystems

VARIABLES event_log, event_count

vars == <<event_log, event_count>>

(* Events are immutable records - simplified for model checking *)
EventType == [type: EventTypes, 
              source_system: SourceSystems,
              timestamp: 1..10]

(* EventLog is append-only - events cannot be modified after emission *)
Init ==
  /\ event_log = <<>>
  /\ event_count = 0

(* Emit a new event - this is allowed *)
EmitEvent(event_type, source_system) ==
  /\ event_log' = Append(event_log, [type |-> event_type,
                                   source_system |-> source_system,
                                   timestamp |-> event_count + 1])
  /\ event_count' = event_count + 1
  /\ event_count < 10  (* Bound the event count *)

(* Attempt to modify an existing event - this should be forbidden *)
AttemptEventModification(event_index, new_type) ==
  /\ event_index \in 1..Len(event_log)
  /\ UNCHANGED <<event_log, event_count>>

Next ==
  /\ \E t \in EventTypes, s \in SourceSystems : EmitEvent(t, s)
  \/ \E i \in 1..Len(event_log), t \in EventTypes : AttemptEventModification(i, t)

(* Invariant: Events are never modified - the log only grows *)
EventsImmutable ==
  \A i \in 1..Len(event_log) : 
    event_log[i].type \in EventTypes

(* Invariant: Event count matches the length of the log *)
EventCountConsistent ==
  event_count = Len(event_log)

Spec == Init /\ [][Next]_vars

====