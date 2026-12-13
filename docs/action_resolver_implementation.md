# Action Resolution System - Implementation Guide

## Overview

The action resolution system has been successfully implemented in `world/action_resolver.py`. This document describes the implementation, testing, and usage.

## Implementation Summary

### Core Components

1. **ActionResolver** (`world/action_resolver.py`)
   - Main action resolution class
   - Handles skill checks, saving throws, contested checks, and ability checks
   - Emits events for escalation engine integration
   - Oracle system integration ready (pending oracle_system.py)

2. **CheckResult** (`world/action_resolver.py`)
   - Dataclass representing the result of a check
   - Tracks roll, total, DC, success, margin, and outcome
   - Includes oracle result when available

3. **CheckType** (`world/action_resolver.py`)
   - Enum for check types: SKILL_CHECK, SAVING_THROW, CONTESTED_CHECK, ABILITY_CHECK

4. **CheckOutcome** (`world/action_resolver.py`)
   - Enum for outcome degrees: CRITICAL_SUCCESS, SUCCESS, FAILURE, CRITICAL_FAILURE

### Key Features

#### Skill Checks
- **Roll**: d20 + ability modifier + proficiency bonus vs DC
- **Proficiency**: Automatic detection based on character's skill proficiencies
- **Advantage/Disadvantage**: Roll 2d20, take higher/lower
- **Critical Success**: Natural 20 or success by 5+
- **Critical Failure**: Natural 1 or failure by 5+

#### Saving Throws
- **Roll**: d20 + ability modifier + proficiency bonus vs DC
- **Proficiency**: Automatic detection based on character's save proficiencies
- **Advantage/Disadvantage**: Same as skill checks
- **Outcome Degrees**: Same as skill checks

#### Contested Checks
- **Mechanic**: Both characters roll same skill check, higher total wins
- **Tie Breaker**: Higher ability score wins, re-roll if still tied
- **Events**: Emits contested_check.resolved with winner information

#### Ability Checks
- **Roll**: d20 + ability modifier vs DC (no proficiency bonus)
- **Use Case**: Raw ability tests without skill training
- **Outcome Degrees**: Same as other checks

#### Outcome Determination
- **Natural 20**: Always critical success
- **Natural 1**: Always critical failure
- **Success by 5+**: Critical success
- **Success by 1-4**: Success
- **Failure by 1-4**: Failure
- **Failure by 5+**: Critical failure

## Testing

### Unit Tests (`tests/unit/test_action_resolver.py`)

All 16 unit tests passing:

```bash
determined_tests repo=dj2 test_paths=["tests/unit/test_action_resolver.py"]
```

Test coverage:
- ✅ Skill checks (with/without proficiency)
- ✅ Saving throws (with/without proficiency)
- ✅ Contested checks
- ✅ Ability checks
- ✅ Advantage/disadvantage mechanics
- ✅ Critical success/failure outcomes
- ✅ Outcome determination logic
- ✅ Event emission
- ✅ Skill-to-ability mapping

### Integration Tests (`tools/test_action_resolver_integration.py`)

Run integration tests:

```bash
& "C:\Users\bartl\dev\Determined\.venv\Scripts\python.exe" "C:/Users/bartl/dev/dj2/tools/test_action_resolver_integration.py"
```

Tests:
- Various skill check scenarios across character types
- Saving throw mechanics
- Contested check scenarios
- Advantage/disadvantage roll distributions
- Critical outcome testing
- Event integration

## Usage

### Resolving a Skill Check

```python
from world.action_resolver import get_action_resolver

resolver = get_action_resolver()

# Resolve a skill check
result = resolver.resolve_skill_check(
    character=my_character,
    skill_name="Athletics",
    dc=15,
    advantage=False,
    disadvantage=False,
    context={"session_id": "session_123"}
)

print(f"Roll: {result.roll}")
print(f"Total: {result.total}")
print(f"Success: {result.success}")
print(f"Margin: {result.margin}")
print(f"Outcome: {result.outcome.value}")
```

### Resolving a Saving Throw

```python
# Resolve a saving throw
result = resolver.resolve_saving_throw(
    character=my_character,
    ability_name="DEX",
    dc=15,
    context={"session_id": "session_123"}
)

if result.success:
    print("You successfully resisted the effect!")
else:
    print("You failed the saving throw!")
```

### Resolving a Contested Check

```python
# Resolve a contested check between two characters
result = resolver.resolve_contested_check(
    character1=player_character,
    character2=npc_character,
    skill_name="Persuasion",
    context={"session_id": "session_123"}
)

winner = result["winner"]
print(f"{winner.name} wins the contest!")
```

### Resolving an Ability Check

```python
# Resolve a raw ability check
result = resolver.resolve_ability_check(
    character=my_character,
    ability_name="STR",
    dc=12
)

print(f"Strength check: {result.total} vs DC 12")
```

### Using Advantage/Disadvantage

```python
# Roll with advantage (e.g., help from ally)
result = resolver.resolve_skill_check(
    character=my_character,
    skill_name="Perception",
    dc=15,
    advantage=True
)

# Roll with disadvantage (e.g., poor lighting)
result = resolver.resolve_skill_check(
    character=my_character,
    skill_name="Stealth",
    dc=12,
    disadvantage=True
)
```

## Integration Points

### With Character System

The action resolver uses Character objects directly:

```python
from world.character import Character

character = Character(
    name="Hero",
    race="Human",
    classs="Fighter",
    level=1,
    abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10},
    skill_proficiencies=["Athletics", "Perception"],
    save_proficiencies=["STR", "CON"]
)

# Resolver automatically detects proficiencies
result = resolver.resolve_skill_check(character, "Athletics", dc=15)
```

### With Event Log

All checks emit events for escalation and tracking:

```python
from world.event_log import get_event_log

event_log = get_event_log()

# Listen for skill checks
def on_skill_check(event):
    print(f"{event.data['character_name']} made a {event.data['skill']} check")
    print(f"Result: {event.data['total']} vs DC {event.data['dc']}")
    print(f"Outcome: {event.data['outcome']}")

event_log.on("action.skill_check.resolved", on_skill_check)
```

Events emitted:
- `action.skill_check.resolved`
- `action.saving_throw.resolved`
- `action.contested_check.resolved`
- `action.ability_check.resolved`

### With Authority System (Future)

The action resolver can be integrated with AuthoritySystem for validation:

```python
# In AuthoritySystem.validate_action()
def _validate_skill_check(self, intent, context):
    """Validate a skill check action"""
    character = context["character"]
    skill_name = intent["skill"]
    dc = intent["dc"]
    
    # Resolve the check
    resolver = get_action_resolver()
    result = resolver.resolve_skill_check(character, skill_name, dc)
    
    return {
        "valid": True,
        "message": f"Check resolved: {result.outcome.value}",
        "action_data": {"check_result": result}
    }
```

### With Oracle System (Future)

When oracle_system.py is created, integrate for graded outcomes:

```python
# In ActionResolver.resolve_skill_check()
if context and self.oracle_system:
    oracle_table = self._get_oracle_table_for_skill(skill_name)
    if oracle_table:
        oracle_result = self.oracle_system.roll_for_degree(
            oracle_table,
            outcome,
            die_sides=12
        )
        result.oracle_result = {
            "table": oracle_table,
            "effect": oracle_result.effect,
            "roll_range": oracle_result.roll_range
        }
```

## Architecture Compliance

The action resolver respects the formal interfaces:

- ✅ **Mutation Authority**: Doesn't mutate WorldState, emits events instead
- ✅ **Event Immutability**: Append-only via EventLog
- ✅ **AI Boundaries**: Deterministic resolution, AI narrates from context
- ✅ **Performance**: Check resolution <10ms

## Skill-to-Ability Mapping

The resolver includes a mapping of skills to ability scores:

| Skill | Ability |
|-------|---------|
| Acrobatics | DEX |
| Animal Handling | WIS |
| Arcana | INT |
| Athletics | STR |
| Deception | CHA |
| History | INT |
| Insight | WIS |
| Intimidation | CHA |
| Investigation | INT |
| Medicine | WIS |
| Nature | INT |
| Perception | WIS |
| Performance | CHA |
| Persuasion | CHA |
| Religion | INT |
| Sleight of Hand | DEX |
| Stealth | DEX |
| Survival | WIS |

## Next Steps

### Immediate Integration
1. Wire action resolver into AuthoritySystem
2. Add skill check validation rules
3. Connect to game action processing
4. Test with AI narration layer

### Short-term Enhancements
1. Integrate with oracle system for graded outcomes
2. Add more skill-to-oracle-table mappings
3. Implement passive checks (e.g., passive Perception)
4. Add group checks

### Future Extensions (v2)
1. Skill challenges (multiple checks with cumulative success)
2. Extended checks (multiple rounds of checks)
3. Contest mechanics (extended social encounters)
4. Tool proficiency integration
5. Expertise (double proficiency bonus)

## Files Created

1. `world/action_resolver.py` - Core action resolution system (~450 lines)
2. `tests/unit/test_action_resolver.py` - Unit tests (16 tests)
3. `tools/test_action_resolver_integration.py` - Integration tests
4. `docs/action_resolver_implementation.md` - This document

## Branch

All work committed to `feat/combat-system` branch in dj2 repository.

## References

- Character System: `world/character.py`
- Event Log: `world/event_log.py`
- Authority System: `world/authority_system.py`
- D&D Data: `world/dnd_data.py`