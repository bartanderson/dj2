"""
Integration tests for the action resolution system.

This demonstrates how the action resolver integrates with:
- Character system
- Event log
- Oracle system (when available)
- Authority system
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from world.action_resolver import ActionResolver, CheckType, CheckOutcome
from world.character import Character
from world.event_log import get_event_log
import random


def test_skill_check_scenarios():
    """Test various skill check scenarios"""
    print("\n" + "="*60)
    print("SKILL CHECK SCENARIOS")
    print("="*60)
    
    resolver = ActionResolver()
    
    # Create test characters with different ability scores
    characters = [
        Character(
            name="Strong Fighter",
            race="Human",
            classs="Fighter",
            level=1,
            abilities={"STR": 18, "DEX": 12, "CON": 16, "INT": 8, "WIS": 10, "CHA": 10},
            skill_proficiencies=["Athletics"],
            save_proficiencies=["STR", "CON"]
        ),
        Character(
            name="Cunning Rogue",
            race="Halfling",
            classs="Rogue",
            level=1,
            abilities={"STR": 8, "DEX": 18, "CON": 14, "INT": 12, "WIS": 10, "CHA": 14},
            skill_proficiencies=["Stealth", "Deception"],
            save_proficiencies=["DEX", "INT"]
        ),
        Character(
            name="Wise Wizard",
            race="Human",
            classs="Wizard",
            level=1,
            abilities={"STR": 8, "DEX": 12, "CON": 10, "INT": 18, "WIS": 16, "CHA": 12},
            skill_proficiencies=["Arcana", "History"],
            save_proficiencies=["INT", "WIS"]
        ),
    ]
    
    # Test various skill checks
    test_cases = [
        ("Athletics", 15, "Climbing a wall"),
        ("Stealth", 12, "Sneaking past guards"),
        ("Persuasion", 18, "Convincing a king"),
        ("Perception", 14, "Noticing hidden details"),
    ]
    
    for char in characters:
        print(f"\n{char.name} ({char.classs.name if hasattr(char.classs, 'name') else char.classs}):")
        
        for skill_name, dc, description in test_cases:
            random.seed(42)  # Fixed seed for consistent results
            
            result = resolver.resolve_skill_check(
                character=char,
                skill_name=skill_name,
                dc=dc
            )
            
            status = "SUCCESS" if result.success else "FAILURE"
            print(f"  {description} (DC {dc}):")
            print(f"    Rolled {result.roll} + {result.ability_modifier} (ability) + {result.proficiency_bonus} (prof) = {result.total}")
            print(f"    {status} - Margin: {result.margin:+d}, Outcome: {result.outcome.value}")


def test_saving_throw_scenarios():
    """Test various saving throw scenarios"""
    print("\n" + "="*60)
    print("SAVING THROW SCENARIOS")
    print("="*60)
    
    resolver = ActionResolver()
    
    char = Character(
        name="Test Hero",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10},
        save_proficiencies=["STR", "CON"]
    )
    
    # Test various saving throws
    test_cases = [
        ("STR", 15, "Resisting being pushed"),
        ("DEX", 12, "Dodging a fireball"),
        ("CON", 14, "Resisting poison"),
        ("WIS", 16, "Resisting mind control"),
    ]
    
    print(f"\n{char.name}:")
    
    for ability_name, dc, description in test_cases:
        random.seed(42)
        
        result = resolver.resolve_saving_throw(
            character=char,
            ability_name=ability_name,
            dc=dc
        )
        
        status = "SUCCESS" if result.success else "FAILURE"
        has_prof = " (proficient)" if result.proficiency_bonus > 0 else ""
        
        print(f"  {description} (DC {dc}):")
        print(f"    {ability_name} save{has_prof}: Rolled {result.roll} + {result.ability_modifier} + {result.proficiency_bonus} = {result.total}")
        print(f"    {status} - Margin: {result.margin:+d}, Outcome: {result.outcome.value}")


def test_contested_check_scenarios():
    """Test contested checks between characters"""
    print("\n" + "="*60)
    print("CONTESTED CHECK SCENARIOS")
    print("="*60)
    
    resolver = ActionResolver()
    
    # Create characters for contested checks
    strong_char = Character(
        name="Strong Character",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 18, "DEX": 10, "CON": 16, "INT": 8, "WIS": 10, "CHA": 10},
        skill_proficiencies=["Athletics"]
    )
    
    agile_char = Character(
        name="Agile Character",
        race="Elf",
        classs="Rogue",
        level=1,
        abilities={"STR": 10, "DEX": 18, "CON": 12, "INT": 14, "WIS": 10, "CHA": 12},
        skill_proficiencies=["Acrobatics"]
    )
    
    # Test contested checks
    test_cases = [
        ("Athletics", "Arm wrestling contest"),
        ("Acrobatics", "Acrobatic display contest"),
    ]
    
    for skill_name, description in test_cases:
        print(f"\n{description} ({skill_name}):")
        
        random.seed(42)
        
        result = resolver.resolve_contested_check(
            character1=strong_char,
            character2=agile_char,
            skill_name=skill_name
        )
        
        result1 = result["character1_result"]
        result2 = result["character2_result"]
        winner = result["winner"]
        
        print(f"  {strong_char.name}: {result1.total} (rolled {result1.roll})")
        print(f"  {agile_char.name}: {result2.total} (rolled {result2.roll})")
        print(f"  Winner: {winner.name}")


def test_advantage_disadvantage():
    """Test advantage and disadvantage mechanics"""
    print("\n" + "="*60)
    print("ADVANTAGE/DISADVANTAGE TESTS")
    print("="*60)
    
    resolver = ActionResolver()
    
    char = Character(
        name="Test Character",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10},
        skill_proficiencies=["Athletics"]
    )
    
    # Test normal, advantage, and disadvantage rolls
    print("\nTesting 100 rolls with each condition:")
    
    conditions = [
        ("Normal", False, False),
        ("Advantage", True, False),
        ("Disadvantage", False, True),
    ]
    
    for condition_name, advantage, disadvantage in conditions:
        rolls = []
        for _ in range(100):
            random.seed()  # Random seed for this test
            
            result = resolver.resolve_skill_check(
                character=char,
                skill_name="Athletics",
                dc=15,
                advantage=advantage,
                disadvantage=disadvantage
            )
            rolls.append(result.roll)
        
        avg_roll = sum(rolls) / len(rolls)
        min_roll = min(rolls)
        max_roll = max(rolls)
        
        print(f"\n{condition_name}:")
        print(f"  Average: {avg_roll:.2f}")
        print(f"  Min: {min_roll}, Max: {max_roll}")
        print(f"  Distribution: {sorted(set(rolls))[:10]}...")


def test_critical_outcomes():
    """Test critical success and failure outcomes"""
    print("\n" + "="*60)
    print("CRITICAL OUTCOME TESTS")
    print("="*60)
    
    resolver = ActionResolver()
    
    char = Character(
        name="Test Character",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10}
    )
    
    # Test various outcomes
    print("\nTesting outcome determination:")
    
    test_cases = [
        (20, 0, "Natural 20"),
        (1, 0, "Natural 1"),
        (15, 5, "Success by 5"),
        (15, 3, "Success by 3"),
        (15, -2, "Failure by 2"),
        (15, -6, "Failure by 6"),
    ]
    
    for roll, margin, description in test_cases:
        outcome = resolver._determine_outcome(roll, margin)
        print(f"  {description} (roll={roll}, margin={margin:+d}): {outcome.value}")


def test_event_integration():
    """Test that events are properly emitted"""
    print("\n" + "="*60)
    print("EVENT INTEGRATION TESTS")
    print("="*60)
    
    resolver = ActionResolver()
    event_log = get_event_log()
    event_log.clear()
    
    char = Character(
        name="Test Character",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10},
        skill_proficiencies=["Athletics"]
    )
    
    random.seed(42)
    
    # Resolve a skill check
    result = resolver.resolve_skill_check(
        character=char,
        skill_name="Athletics",
        dc=15
    )
    
    # Check that event was emitted
    events = event_log.get_events("action.skill_check.resolved")
    
    print(f"\nSkill check resolved:")
    print(f"  Character: {char.name}")
    print(f"  Skill: Athletics")
    print(f"  DC: 15")
    print(f"  Result: {result.total} ({'success' if result.success else 'failure'})")
    print(f"  Events emitted: {len(events)}")
    
    if events:
        event = events[0]
        print(f"  Event data:")
        print(f"    Character ID: {event.data['character_id']}")
        print(f"    Skill: {event.data['skill']}")
        print(f"    Roll: {event.data['roll']}")
        print(f"    Total: {event.data['total']}")
        print(f"    Success: {event.data['success']}")
        print(f"    Outcome: {event.data['outcome']}")


def run_all_tests():
    """Run all integration tests"""
    print("\n" + "="*60)
    print("RUNNING ACTION RESOLVER INTEGRATION TESTS")
    print("="*60)
    
    test_skill_check_scenarios()
    test_saving_throw_scenarios()
    test_contested_check_scenarios()
    test_advantage_disadvantage()
    test_critical_outcomes()
    test_event_integration()
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    run_all_tests()