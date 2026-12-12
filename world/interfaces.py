"""
Formal Interface Contracts for dj2 Architecture

This module defines the formal interfaces that enforce the architectural
boundaries specified in 00A ARCHITECTURAL_CONSTITUTION.md and 00B SYSTEM_CONSTRAINTS.md.

These interfaces make the architectural constraints executable and verifiable.
"""

from typing import Protocol, Dict, List, Optional, Any, Set
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


# ============================================================================
# Core Data Types
# ============================================================================

@dataclass
class Event:
    """Immutable event record - EventLog authority"""
    type: str
    data: Dict[str, Any]
    source_system: str
    actor_id: Optional[str] = None
    depth: int = 0
    timestamp: Optional[str] = None


@dataclass
class ValidatedAction:
    """Validated action from AdjudicationEngine"""
    valid: bool
    action_type: str
    action_data: Dict[str, Any]
    message: str = ""
    requires_tool: bool = False
    tool_name: Optional[str] = None
    tool_params: Optional[Dict[str, Any]] = None
    needs_roll: bool = False
    roll_spec: Optional[Dict[str, Any]] = None


# ============================================================================
# Authority Boundary Interfaces
# ============================================================================

class WorldStateInterface(Protocol):
    """
    Canonical simulation truth - READ-ONLY access only.
    
    Authority: WorldState is the canonical simulation truth.
    No other system may silently redefine canonical world truth.
    """
    
    def get_entities_in_location(self, location_id: str) -> Set[str]:
        """Return set of entity IDs present in the given location."""
        ...
    
    def get_character(self, character_id: str) -> Optional[Any]:
        """Get character by ID."""
        ...
    
    def get_current_location(self) -> Optional[Any]:
        """Get current location."""
        ...
    
    def get_world_state(self) -> Dict[str, Any]:
        """Get complete world state (read-only)."""
        ...


class EventLogInterface(Protocol):
    """
    Authoritative causal history - APPEND-ONLY access.
    
    Authority: EventLog defines what happened, when, and which systems emitted it.
    Events are immutable after emission. No system may rewrite prior events.
    """
    
    def emit(self, event_type: str, data: Dict[str, Any], source_system: str, 
             actor_id: Optional[str] = None, depth: int = 0) -> None:
        """Emit a new event (append-only)."""
        ...
    
    def get_events(self, event_type: Optional[str] = None, limit: int = 100) -> List[Event]:
        """Get events (read-only)."""
        ...
    
    def get_all_events(self) -> List[Event]:
        """Get all events (read-only)."""
        ...


class AdjudicationInterface(Protocol):
    """
    ONLY system that mutates canonical WorldState.
    
    Authority: Only adjudication-like systems mutate canonical simulation state.
    This is the exclusive mutation authority.
    """
    
    def validate_action(self, intent: Dict[str, Any], context: Dict[str, Any]) -> ValidatedAction:
        """Validate an action intent."""
        ...
    
    def execute_action(self, validated: ValidatedAction) -> Dict[str, Any]:
        """Execute a validated action (MUTATION AUTHORITY)."""
        ...
    
    def validate_creation_action(self, action: Dict[str, Any], context: Dict[str, Any]) -> ValidatedAction:
        """Validate character creation action."""
        ...


class EscalationInterface(Protocol):
    """
    Deterministic causal propagation layer.
    
    Authority: Only EscalationEngine propagates event depth.
    May: evaluate rules, emit derived events, generate contextual effects.
    Must NOT: rewrite prior events, mutate canonical WorldState directly.
    """
    
    def process_event(self, event: Event) -> None:
        """Process an event through escalation rules."""
        ...
    
    def emit_event(self, parent_event: Event, event_type: str, data: Dict[str, Any], 
                   source_system: str) -> None:
        """Emit a derived event (depth = parent.depth + 1)."""
        ...
    
    def get_active_effects(self) -> Dict[str, Any]:
        """Get active escalation effects (read-only)."""
        ...


class ContextBuilderInterface(Protocol):
    """
    Deterministic perception and context assembly layer.
    
    Authority: Only ContextBuilder determines final visibility state for a build cycle.
    ContextBuilder is a consumer of simulation state, not a mutator.
    """
    
    def build(self, session_id: str) -> Dict[str, Any]:
        """Build unified context for session (visibility computed exactly once)."""
        ...
    
    def compute_visibility(self, character_id: str) -> Dict[str, Set[str]]:
        """Compute visibility (exactly once per build cycle)."""
        ...


class AIInterface(Protocol):
    """
    Presentation and expression layer only.
    
    Authority: AI systems never become authoritative simulation actors.
    May: narrate, summarize, contextualize, roleplay, generate prose.
    Must NOT: mutate authoritative state, invent canonical truth, bypass deterministic systems.
    """
    
    def generate_response(self, context: Dict[str, Any], user_input: str) -> str:
        """Generate AI response (narration only, no state mutation)."""
        ...
    
    def process_command(self, natural_language: str) -> Dict[str, Any]:
        """Process natural language command (read-only queries only)."""
        ...


# ============================================================================
# FSM Guard and Action Registries
# ============================================================================

class GuardRegistry(Protocol):
    """Guard functions that validate FSM state transitions."""
    
    def __call__(self, context: Dict[str, Any]) -> bool:
        """Guard function - returns True if transition is allowed."""
        ...


class ActionRegistry(Protocol):
    """Action functions that execute FSM transitions."""
    
    def __call__(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Action function - executes transition and returns result."""
        ...


class TransactionConfig(Protocol):
    """Configuration for transaction FSMs (buy/sell/barter)."""
    
    name: str
    json_path: str
    guard_registry: Dict[str, GuardRegistry]
    action_registry: Dict[str, ActionRegistry]
    is_barter: bool = False


# ============================================================================
# System Integration Interfaces
# ============================================================================

class SystemOrchestrator(Protocol):
    """
    Orchestrates the deterministic simulation pipeline.
    
    Enforces execution order: EventLog -> EscalationEngine -> ContextBuilder -> AdjudicationEngine
    """
    
    def process_player_action(self, session_id: str, action: Dict[str, Any]) -> Dict[str, Any]:
        """Process player action through the full pipeline."""
        ...
    
    def build_context(self, session_id: str) -> Dict[str, Any]:
        """Build context for AI presentation layer."""
        ...


# ============================================================================
# Architectural Constraint Verification
# ============================================================================

class ArchitecturalVerifier:
    """
    Verifies that architectural constraints are respected at runtime.
    
    This class can be used to validate that:
    1. Only AdjudicationEngine mutates WorldState
    2. Only EscalationEngine propagates event depth
    3. Only ContextBuilder determines visibility
    4. EventLog is immutable after emission
    5. AI systems never become authoritative simulation actors
    """
    
    @staticmethod
    def verify_depth_propagation(event: Event, source_system: str) -> bool:
        """
        Verify that only EscalationEngine can increase depth.
        
        Returns True if depth propagation is correct.
        """
        if source_system == "escalation_engine":
            return event.depth >= 0  # Escalation can set depth
        else:
            return event.depth == 0  # Others must use depth=0
    
    @staticmethod
    def verify_event_immutability(original: Event, modified: Event) -> bool:
        """
        Verify that events are immutable after emission.
        
        Returns True if event is unchanged.
        """
        return (original.type == modified.type and 
                original.data == modified.data and 
                original.source_system == modified.source_system and
                original.depth == modified.depth)
    
    @staticmethod
    def verify_authority_boundary(system_name: str, operation: str) -> bool:
        """
        Verify that a system respects its authority boundary.
        
        Returns True if the operation is allowed for this system.
        """
        mutation_operations = {"mutate_world_state", "execute_action", "update_entity"}
        read_operations = {"get_entities", "get_character", "get_events", "build_context"}
        
        if system_name == "adjudication_engine":
            return operation in mutation_operations or operation in read_operations
        elif system_name == "escalation_engine":
            return operation in read_operations  # Can only read, not mutate
        elif system_name == "context_builder":
            return operation in read_operations  # Consumer only
        elif system_name == "ai_system":
            return operation in read_operations  # Presentation only
        else:
            return False  # Unknown system
    
    @staticmethod
    def verify_with_authority_system(system_name: str, operation: str, authority_system) -> bool:
        """
        Verify that a system respects its authority boundary using the existing AuthoritySystem.
        
        This connects the formal verification infrastructure to the existing validation infrastructure.
        """
        # Use the existing AuthoritySystem's validation logic
        # This would integrate with the actual validation rules in the codebase
        return ArchiverVerifier.verify_authority_boundary(system_name, operation)


# ============================================================================
# Type Aliases for Convenience
# ============================================================================

# FSM-related types
GuardFunction = Callable[[Dict[str, Any]], bool]
ActionFunction = Callable[[Dict[str, Any]], Dict[str, Any]]

# Context types
UnifiedContext = Dict[str, Any]
AdjudicationRequest = Dict[str, Any]
AdjudicationResponse = Dict[str, Any]