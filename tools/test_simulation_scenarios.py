"""
Test Simulation Scenarios

This file provides concrete test scenarios for each game system.
Use these to test and balance individual components before integration.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.simulation_harness import (
    SimulationHarness,
    SimulationResult,
    CharacterPersona,
)
from world.character import Character
from world import dnd_data


def test_skill_checks():
    """Test skill check resolution across different ability scores and targets"""
    print("\n" + "="*60)
    print("SKILL CHECK TESTS")
    print("="*60)
    
    harness = SimulationHarness(seed=42)
    
    # Test various ability scores and target numbers
    test_cases = [
        (8, 2, 10, "Low ability, easy target"),
        (12, 2, 10, "Average ability, easy target"),
        (16, 2, 14, "High ability, medium target"),
        (18, 2, 18, "Very high ability, hard target"),
        (10, 2, 14, "Average ability, medium target"),
        (14, 3, 16, "Good ability, hard target"),
    ]
    
    for ability_score, proficiency, target_number, description in test_cases:
        print(f"\n{description}:")
        print(f"  Ability: {ability_score}, Prof: +{proficiency}, TN: {target_number}")
        
        metrics = harness.simulate_skill_check(
            ability_score=ability_score,
            proficiency_bonus=proficiency,
            target_number=target_number,
            num_runs=1000
        )
        
        harness.print_report(metrics, f"Skill Check: {description}")


def test_combat_balance():
    """Test combat balance across different encounter compositions"""
    print("\n" + "="*60)
    print("COMBAT BALANCE TESTS")
    print("="*60)
    
    harness = SimulationHarness(seed=42)
    
    # Define party compositions
    party_templates = [
        {
            "name": "Balanced Party",
            "characters": [
                {"name": "Fighter", "hp": 12, "ac": 16, "damage": "1d8+3"},
                {"name": "Cleric", "hp": 10, "ac": 14, "damage": "1d6+2"},
                {"name": "Wizard", "hp": 8, "ac": 12, "damage": "1d6+1"},
            ]
        },
        {
            "name": "Melee Heavy",
            "characters": [
                {"name": "Fighter", "hp": 12, "ac": 16, "damage": "1d8+3"},
                {"name": "Barbarian", "hp": 14, "ac": 15, "damage": "1d10+3"},
                {"name": "Rogue", "hp": 10, "ac": 14, "damage": "1d6+2"},
            ]
        },
        {
            "name": "Caster Heavy",
            "characters": [
                {"name": "Wizard", "hp": 8, "ac": 12, "damage": "1d6+1"},
                {"name": "Sorcerer", "hp": 8, "ac": 12, "damage": "1d6+1"},
                {"name": "Fighter", "hp": 12, "ac": 16, "damage": "1d8+3"},
            ]
        },
    ]
    
    # Define monster compositions
    monster_templates = [
        {
            "name": "Small Group",
            "monsters": [
                {"name": "Goblin", "hp": 5, "ac": 13, "damage": "1d4+1"},
                {"name": "Goblin", "hp": 5, "ac": 13, "damage": "1d4+1"},
                {"name": "Goblin", "hp": 5, "ac": 13, "damage": "1d4+1"},
            ]
        },
        {
            "name": "Medium Group",
            "monsters": [
                {"name": "Orc", "hp": 10, "ac": 11, "damage": "1d8+2"},
                {"name": "Orc", "hp": 10, "ac": 11, "damage": "1d8+2"},
                {"name": "Wolf", "hp": 8, "ac": 12, "damage": "1d6+1"},
            ]
        },
        {
            "name": "Large Group",
            "monsters": [
                {"name": "Ogre", "hp": 15, "ac": 10, "damage": "1d10+3"},
                {"name": "Orc", "hp": 10, "ac": 11, "damage": "1d8+2"},
                {"name": "Orc", "hp": 10, "ac": 11, "damage": "1d8+2"},
                {"name": "Goblin", "hp": 5, "ac": 13, "damage": "1d4+1"},
            ]
        },
    ]
    
    # Test each combination
    for party_template in party_templates:
        for monster_template in monster_templates:
            print(f"\n{party_template['name']} vs {monster_template['name']}:")
            
            metrics = harness.simulate_combat_encounter(
                party=party_template["characters"],
                monsters=monster_template["monsters"],
                num_runs=1000
            )
            
            harness.print_report(metrics, f"{party_template['name']} vs {monster_template['name']}")


def test_encounter_generation():
    """Test encounter generation across different levels and difficulties"""
    print("\n" + "="*60)
    print("ENCOUNTER GENERATION TESTS")
    print("="*60)
    
    harness = SimulationHarness(seed=42)
    
    # Test different party levels and difficulties
    test_cases = [
        (1, "easy", "Level 1 party, easy encounter"),
        (1, "medium", "Level 1 party, medium encounter"),
        (3, "medium", "Level 3 party, medium encounter"),
        (5, "hard", "Level 5 party, hard encounter"),
        (8, "deadly", "Level 8 party, deadly encounter"),
        (10, "medium", "Level 10 party, medium encounter"),
    ]
    
    for party_level, difficulty, description in test_cases:
        print(f"\n{description}:")
        
        metrics = harness.simulate_encounter_generation(
            party_level=party_level,
            difficulty=difficulty,
            num_runs=1000
        )
        
        harness.print_report(metrics, f"Encounter Generation: {description}")


def test_persona_driven_simulation():
    """Test persona-driven characters making decisions"""
    print("\n" + "="*60)
    print("PERSONA-DRIVEN SIMULATION TESTS")
    print("="*60)
    
    # Define personas
    personas = [
        CharacterPersona("Aggressive Alice", "Bold and direct", "aggressive"),
        CharacterPersona("Cautious Charlie", "Careful and careful", "cautious"),
        CharacterPersona("Diplomatic Dana", "Talk first, fight later", "diplomatic"),
        CharacterPersona("Creative Chris", "Find unconventional solutions", "creative"),
    ]
    
    # Test decision making
    options = ["fight", "flee", "parley", "hide", "negotiate"]
    
    for persona in personas:
        print(f"\n{persona.name} ({persona.personality}):")
        
        decisions = {}
        for _ in range(100):
            decision = persona.make_decision(options, {})
            decisions[decision] = decisions.get(decision, 0) + 1
        
        print("  Decision distribution:")
        for decision, count in sorted(decisions.items(), key=lambda x: x[1], reverse=True):
            print(f"    {decision}: {count} ({count}%)")


def test_damage_calculation():
    """Test damage calculation across different weapons and scenarios"""
    print("\n" + "="*60)
    print("DAMAGE CALCULATION TESTS")
    print("="*60)
    
    harness = SimulationHarness(seed=42)
    
    # Test different damage dice
    damage_tests = [
        ("1d4+1", "Dagger"),
        ("1d6+2", "Shortsword"),
        ("1d8+3", "Longsword"),
        ("1d10+3", "Greataxe"),
        ("2d6+2", "Two-handed weapon"),
        ("1d4+1", "Sneak attack"),
    ]
    
    for damage_string, weapon_name in damage_tests:
        print(f"\n{weapon_name} ({damage_string}):")
        
        rolls = []
        for _ in range(1000):
            result = harness.dice_roller.roll(damage_string)
            rolls.append(result["total"])
        
        avg_damage = sum(rolls) / len(rolls)
        min_damage = min(rolls)
        max_damage = max(rolls)
        
        print(f"  Average: {avg_damage:.2f}")
        print(f"  Min: {min_damage}")
        print(f"  Max: {max_damage}")
        print(f"  Distribution: {sorted(set(rolls))[:10]}...")


def run_all_tests():
    """Run all simulation tests"""
    print("\n" + "="*60)
    print("RUNNING ALL SIMULATION TESTS")
    print("="*60)
    
    test_skill_checks()
    test_combat_balance()
    test_encounter_generation()
    test_persona_driven_simulation()
    test_damage_calculation()
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    run_all_tests()
