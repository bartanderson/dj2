---- MODULE SimpleCounter ----
EXTENDS Naturals

CONSTANTS MaxCount

VARIABLES count

vars == <<count>>

TypeOK == count \in 0..MaxCount

Init == count = 0

Increment == /\ count < MaxCount
             /\ count' = count + 1

Decrement == /\ count > 0
             /\ count' = count - 1

Next == Increment \/ Decrement

(* Safety property - count should never be negative *)
Safety == [](count >= 0)

(* For model checking, we check the state predicate directly *)
NonNegative == count >= 0

Spec == Init /\ [][Next]_vars

====