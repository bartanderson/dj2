---- MODULE MinimalEscalation ----
EXTENDS Integers, Sequences, FiniteSets

CONSTANTS Rules, Actions, EventTypes, MaxDepth

VARIABLES rules, active, depth, processed, stop, events_pending

vars == <<rules, active, depth, processed, stop, events_pending>>

RuleType == [name: {"rule1", "rule2"}, priority: 0..10, stop: BOOLEAN, condition_ok: BOOLEAN, actions: Seq(Actions)]
EventType == [type: EventTypes, depth: Int]
ActRec == [rule: Rules, action: Actions, event: EventType, executed: BOOLEAN]

Init ==
  /\ rules \in [Rules -> RuleType]
  /\ active = <<>>
  /\ depth = 0
  /\ processed = {}
  /\ stop = FALSE
  /\ events_pending \in Seq(EventType)

INV1_Termination == depth <= MaxDepth

EventArrival == 
  /\ events_pending' = Append(events_pending, [type |-> CHOOSE t \in EventTypes : TRUE, depth |-> 0])
  /\ UNCHANGED <<rules, active, depth, processed, stop>>

SimpleProcessEvent ==
  /\ Len(events_pending) > 0
  /\ LET event == Head(events_pending)
         chosen_rule == CHOOSE r \in Rules : TRUE
         chosen_action == CHOOSE a \in (rules[chosen_rule]).actions : TRUE
     IN
     /\ active' = Append(active, [rule |-> chosen_rule, 
                                action |-> chosen_action,
                                event |-> event,
                                executed |-> TRUE])
     /\ depth' = depth + 1
     /\ processed' = processed \cup {{chosen_rule}}
     /\ stop' = FALSE
     /\ events_pending' = Tail(events_pending)
  /\ UNCHANGED rules

Next == EventArrival \/ SimpleProcessEvent

Spec == Init /\ [][Next]_vars

====