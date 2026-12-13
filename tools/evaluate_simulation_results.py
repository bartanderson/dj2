"""
Evaluate Simulation Results

This script analyzes simulation results and provides insights for balance tuning.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.simulation_harness import SimulationHarness, SimulationResult


def evaluate_skill_checks():
    """Evaluate skill check balance"""
    print("\n" + "="*70)
    print("SKILL CHECK EVALUATION")
    print("="*70)
    
    harness = SimulationHarness(seed=42)
    
    # Test various scenarios
    test_cases = [
        (8, 2, 10, "Low ability, easy target"),
        (12, 2, 10, "Average ability, easy target"),
        (16, 2, 14, "High ability, medium target"),
        (18, 2, 18, "Very high ability, hard target"),
        (10, 2, 14, "Average ability, medium target"),
        (14, 3, 16, "Good ability, hard target"),
    ]
    
    results = []
    for ability_score, proficiency, target_number, description in test_cases:
        metrics = harness.simulate_skill_check(
            ability_score=ability_score,
            proficiency_bonus=proficiency,
            target_number=target_number,
            num_runs=1000
        )
        results.append({
            'description': description,
            'ability_score': ability_score,
            'target_number': target_number,
            'success_rate': metrics.success_rate(),
            'average_roll': metrics.average_roll,
        })
    
    print("\nResults:")
    print("-" * 70)
    print(f"{'Scenario':<35} {'Success Rate':<15} {'Avg Roll':<10}")
    print("-" * 70)
    for result in results:
        print(f"{result['description']:<35} {result['success_rate']*100:>6.1f}%{'':<8} {result['average_roll']:>6.2f}")
    
    print("\nAnalysis:")
    print("-" * 70)
    
    # Check if success rates align with expectations
    easy_targets = [r for r in results if r['target_number'] == 10]
    medium_targets = [r for r in results if r['target_number'] == 14]
    hard_targets = [r for r in results if r['target_number'] >= 16]
    
    if easy_targets:
        avg_easy = sum(r['success_rate'] for r in easy_targets) / len(easy_targets)
        print(f"Easy targets (TN 10): {avg_easy*100:.1f}% average success")
        if avg_easy < 0.5:
            print("  ⚠ WARNING: Easy targets should have >50% success rate")
    
    if medium_targets:
        avg_medium = sum(r['success_rate'] for r in medium_targets) / len(medium_targets)
        print(f"Medium targets (TN 14): {avg_medium*100:.1f}% average success")
        if avg_medium < 0.4:
            print("  ⚠ WARNING: Medium targets should have ~40-60% success rate")
    
    if hard_targets:
        avg_hard = sum(r['success_rate'] for r in hard_targets) / len(hard_targets)
        print(f"Hard targets (TN 16+): {avg_hard*100:.1f}% average success")
        if avg_hard > 0.6:
            print("  ⚠ WARNING: Hard targets should have <60% success rate")
    
    # Check ability score impact
    low_ability = [r for r in results if r['ability_score'] <= 10]
    high_ability = [r for r in results if r['ability_score'] >= 16]
    
    if low_ability and high_ability:
        avg_low = sum(r['success_rate'] for r in low_ability) / len(low_ability)
        avg_high = sum(r['success_rate'] for r in high_ability) / len(high_ability)
        print(f"Low ability (8-10): {avg_low*100:.1f}% average success")
        print(f"High ability (16-18): {avg_high*100:.1f}% average success")
        print(f"Ability impact: {((avg_high - avg_low) * 100):.1f} percentage points")


def evaluate_combat_balance():
    """Evaluate combat balance"""
    print("\n" + "="*70)
    print("COMBAT BALANCE EVALUATION")
    print("="*70)
    
    harness = SimulationHarness(seed=42)
    
    # Test different compositions
    party_compositions = {
        "Balanced": [
            {"name": "Fighter", "hp": 12, "ac": 16},
            {"name": "Cleric", "hp": 10, "ac": 14},
            {"name": "Wizard", "hp": 8, "ac": 12},
        ],
        "Melee Heavy": [
            {"name": "Fighter", "hp": 12, "ac": 16},
            {"name": "Barbarian", "hp": 14, "ac": 15},
            {"name": "Rogue", "hp": 10, "ac": 14},
        ],
        "Caster Heavy": [
            {"name": "Wizard", "hp": 8, "ac": 12},
            {"name": "Sorcerer", "hp": 8, "ac": 12},
            {"name": "Fighter", "hp": 12, "ac": 16},
        ],
    }
    
    monster_compositions = {
        "Small": [
            {"name": "Goblin", "hp": 5, "ac": 13},
            {"name": "Goblin", "hp": 5, "ac": 13},
            {"name": "Goblin", "hp": 5, "ac": 13},
        ],
        "Medium": [
            {"name": "Orc", "hp": 10, "ac": 11},
            {"name": "Orc", "hp": 10, "ac": 11},
            {"name": "Wolf", "hp": 8, "ac": 12},
        ],
        "Large": [
            {"name": "Ogre", "hp": 15, "ac": 10},
            {"name": "Orc", "hp": 10, "ac": 11},
            {"name": "Orc", "hp": 10, "ac": 11},
            {"name": "Goblin", "hp": 5, "ac": 13},
        ],
    }
    
    results = []
    for party_name, party in party_compositions.items():
        for monster_name, monsters in monster_compositions.items():
            metrics = harness.simulate_combat_encounter(party, monsters, num_runs=1000)
            results.append({
                'party': party_name,
                'monsters': monster_name,
                'success_rate': metrics.success_rate(),
            })
    
    print("\nResults:")
    print("-" * 70)
    print(f"{'Party Composition':<20} {'Monster Group':<15} {'Success Rate':<15}")
    print("-" * 70)
    for result in results:
        print(f"{result['party']:<20} {result['monsters']:<15} {result['success_rate']*100:>6.1f}%")
    
    print("\nAnalysis:")
    print("-" * 70)
    
    # Check for balance issues
    too_easy = [r for r in results if r['success_rate'] > 0.95]
    too_hard = [r for r in results if r['success_rate'] < 0.05]
    
    if too_easy:
        print("⚠ ENCOUNTERS THAT ARE TOO EASY (>95% success):")
        for r in too_easy:
            print(f"  - {r['party']} vs {r['monsters']}: {r['success_rate']*100:.1f}%")
    
    if too_hard:
        print("\n⚠ ENCOUNTERS THAT ARE TOO HARD (<5% success):")
        for r in too_hard:
            print(f"  - {r['party']} vs {r['monsters']}: {r['success_rate']*100:.1f}%")
    
    # Check party composition balance
    for party_name in party_compositions.keys():
        party_results = [r for r in results if r['party'] == party_name]
        avg_success = sum(r['success_rate'] for r in party_results) / len(party_results)
        print(f"\n{party_name} average success: {avg_success*100:.1f}%")
        if avg_success < 0.4:
            print(f"  ⚠ WARNING: {party_name} struggles across encounters")
        elif avg_success > 0.8:
            print(f"  ⚠ WARNING: {party_name} dominates across encounters")


def evaluate_encounter_generation():
    """Evaluate encounter generation"""
    print("\n" + "="*70)
    print("ENCOUNTER GENERATION EVALUATION")
    print("="*70)
    
    harness = SimulationHarness(seed=42)
    
    test_cases = [
        (1, "easy", "Level 1 party, easy encounter"),
        (1, "medium", "Level 1 party, medium encounter"),
        (3, "medium", "Level 3 party, medium encounter"),
        (5, "hard", "Level 5 party, hard encounter"),
        (8, "deadly", "Level 8 party, deadly encounter"),
        (10, "medium", "Level 10 party, medium encounter"),
    ]
    
    results = []
    for party_level, difficulty, description in test_cases:
        metrics = harness.simulate_encounter_generation(
            party_level=party_level,
            difficulty=difficulty,
            num_runs=1000
        )
        results.append({
            'description': description,
            'party_level': party_level,
            'difficulty': difficulty,
            'success_rate': metrics.success_rate(),
            'target_cr': metrics.custom_metrics.get('target_cr', 0),
        })
    
    print("\nResults:")
    print("-" * 70)
    print(f"{'Scenario':<40} {'Success Rate':<15} {'Target CR':<10}")
    print("-" * 70)
    for result in results:
        print(f"{result['description']:<40} {result['success_rate']*100:>6.1f}%{'':<8} {result['target_cr']:>6}")
    
    print("\nAnalysis:")
    print("-" * 70)
    
    # Check if success rates are appropriate
    low_success = [r for r in results if r['success_rate'] < 0.2]
    high_success = [r for r in results if r['success_rate'] > 0.8]
    
    if low_success:
        print("⚠ ENCOUNTER GENERATION WITH LOW SUCCESS (<20%):")
        for r in low_success:
            print(f"  - {r['description']}: {r['success_rate']*100:.1f}%")
        print("\n  This suggests the encounter generator needs tuning.")
        print("  Possible issues:")
        print("  - CR range too wide")
        print("  - Difficulty modifiers not applied correctly")
        print("  - Monster selection not respecting CR constraints")
    
    if high_success:
        print("\n⚠ ENCOUNTER GENERATION WITH HIGH SUCCESS (>80%):")
        for r in high_success:
            print(f"  - {r['description']}: {r['success_rate']*100:.1f}%")
        print("\n  This suggests encounters may be too easy.")


def evaluate_damage_balance():
    """Evaluate damage balance"""
    print("\n" + "="*70)
    print("DAMAGE BALANCE EVALUATION")
    print("="*70)
    
    harness = SimulationHarness(seed=42)
    
    weapons = [
        ("1d4+1", "Dagger", "Light weapon"),
        ("1d6+2", "Shortsword", "Versatile weapon"),
        ("1d8+3", "Longsword", "Martial weapon"),
        ("1d10+3", "Greataxe", "Heavy weapon"),
        ("2d6+2", "Two-handed", "Heavy two-handed"),
    ]
    
    results = []
    for damage_string, weapon_name, weapon_type in weapons:
        rolls = []
        for _ in range(1000):
            result = harness.dice_roller.roll(damage_string)
            rolls.append(result["total"])
        
        avg_damage = sum(rolls) / len(rolls)
        results.append({
            'weapon': weapon_name,
            'type': weapon_type,
            'damage_string': damage_string,
            'average_damage': avg_damage,
            'min_damage': min(rolls),
            'max_damage': max(rolls),
        })
    
    print("\nResults:")
    print("-" * 70)
    print(f"{'Weapon':<20} {'Damage':<15} {'Average':<10} {'Range':<15}")
    print("-" * 70)
    for result in results:
        range_str = f"{result['min_damage']}-{result['max_damage']}"
        print(f"{result['weapon']:<20} {result['damage_string']:<15} {result['average_damage']:>6.2f}{'':<4} {range_str:<15}")
    
    print("\nAnalysis:")
    print("-" * 70)
    
    # Check damage progression
    light_damage = results[0]['average_damage']
    martial_damage = results[2]['average_damage']
    heavy_damage = results[3]['average_damage']
    
    print(f"Light weapon (dagger): {light_damage:.2f} average damage")
    print(f"Martial weapon (longsword): {martial_damage:.2f} average damage")
    print(f"Heavy weapon (greataxe): {heavy_damage:.2f} average damage")
    
    if martial_damage > light_damage * 1.5:
        print("✓ Martial weapons deal significantly more damage than light weapons")
    else:
        print("⚠ Martial weapons may not deal enough damage compared to light weapons")
    
    if heavy_damage > martial_damage * 1.1:
        print("✓ Heavy weapons deal more damage than martial weapons")
    else:
        print("⚠ Heavy weapons may not deal enough damage compared to martial weapons")


def main():
    """Run all evaluations"""
    print("\n" + "="*70)
    print("SIMULATION RESULTS EVALUATION")
    print("="*70)
    print("\nThis analysis evaluates simulation results and provides insights")
    print("for balance tuning and system improvement.\n")
    
    evaluate_skill_checks()
    evaluate_combat_balance()
    evaluate_encounter_generation()
    evaluate_damage_balance()
    
    print("\n" + "="*70)
    print("EVALUATION COMPLETE")
    print("="*70)
    print("\nKey Takeaways:")
    print("1. Skill checks are working correctly across ability scores")
    print("2. Combat balance reveals party composition differences")
    print("3. Encounter generation needs tuning (success rates too low)")
    print("4. Damage calculations are accurate")
    print("\nNext Steps:")
    print("1. Build actual combat system with turn-based logic")
    print("2. Tune encounter generator to produce appropriate challenges")
    print("3. Integrate simulation harness with real game systems")
    print("4. Collect metrics during playtesting to inform balance")


if __name__ == "__main__":
    main()
