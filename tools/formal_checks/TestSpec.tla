---- MODULE TestSpec ----
EXTENDS Naturals

CONSTANTS Procs

VARIABLES pc, lock

vars == <<pc, lock>>

TypeOK == /\ pc \in [Procs -> {"idle", "waiting", "cs"}]
          /\ lock \in BOOLEAN

Init == pc = [p \in Procs |-> "idle"] /\ lock = FALSE

Request(p) == /\ pc[p] = "idle"
              /\ pc' = [pc EXCEPT ![p] = "waiting"]
              /\ UNCHANGED lock

Acquire(p) == /\ pc[p] = "waiting"
              /\ ~lock
              /\ lock' = TRUE
              /\ pc' = [pc EXCEPT ![p] = "cs"]

Release(p) == /\ pc[p] = "cs"
              /\ lock' = FALSE
              /\ pc' = [pc EXCEPT ![p] = "idle"]

Next == \E p \in Procs : Request(p) \/ Acquire(p) \/ Release(p)

MutualExclusion == \A p, q \in Procs : (pc[p] = "cs" /\ pc[q] = "cs") => p = q

Spec == Init /\ [][Next]_vars
====