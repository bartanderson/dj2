"""
Test the combat system with the simulation harness.

This demonstrates integration between combat_system and simulation_harness
for balance testing and automated playtesting.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from world.combat_system import CombatSystem, CombatOutcome
from world.character import Character
from world.bestiary import Monster
from world.encounter_models import MonsterInstance


def test_combat_balance():
    """Test combat balance across different scenarios"""
    print("\n" + "="*60)
    print("COMBAT SYSTEM BALANCE TESTS")
    print("="*60)
    
    combat_system = CombatSystem()
    
    # Create test characters
    characters = [
        Character(
            name="Fighter",
            race="Human",
            classs="Fighter",
            level=1,
            abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10}
        ),
        Character(
            name="Wizard",
            race="Human",
            classs="Wizard",
            level=1,
            abilities={"STR": 8, "DEX": 14, "CON": 12, "INT": 16, "WIS": 12, "CHA": 10}
        ),
    ]
    
    # Get some monsters from bestiary
    monsters = Monster.all()
    if not monsters:
        print("No monsters found in bestiary!")
        return
    
    test_monsters = monsters[:3]  # Use first 3 monsters
    
    print(f"\nTesting {len(characters)} characters vs {len(test_monsters)} monsters:")
    
    for i, monster in enumerate(test_monsters):
        print(f"\nMonster {i+1}: {monster.name} (CR {monster.cr}, HP {monster.hp}, Defense {monster.defense})")
        
        for char in characters:
            print(f"\n  vs {char.name} ({char.classs.name if hasattr(char.classs, 'name') else char.classs}):")
            
            # Start combat
            monster_instance = MonsterInstance(
                monster_id=monster.id,
                current_hp=monster.hp,
                name=monster.name
            )
            
            result = combat_system.start_combat(
                f"test_{i}_{char.name}",
                char,
                monster_instance
            )
            
            if not result["success"]:
                print(f"    Failed to start combat: {result.get('error')}")
                continue
            
            print(f"    Initiative: Player {result['player_initiative']}, Enemy {result['enemy_initiative']}")
            print(f"    Player goes first: {result['player_first']}")
            
            # Simulate combat rounds
            max_rounds = 20
            rounds_played = 0
            
            for round_num in range(max_rounds):
                # Check victory
                victory_check = combat_system.check_victory(f"test_{i}_{char.name}")
                if victory_check["ended"]:
                    print(f"    Combat ended in {rounds_played} rounds: {victory_check['outcome'].upper()}")
                    break
                
                # Player attack
                attack_result = combat_system.resolve_player_attack(f"test_{i}_{char.name}")
                rounds_played += 1
                
                if attack_result.get("hit"):
                    print(f"    Round {rounds_played}: Player hits for {attack_result['damage']} damage "
                          f"(Enemy HP: {attack_result['target_hp']})")
                else:
                    print(f"    Round {rounds_played}: Player misses")
                
                # Check victory again
                victory_check = combat_system.check_victory(f"test_{i}_{char.name}")
                if victory_check["ended"]:
                    print(f"    Combat ended in {rounds_played} rounds: {victory_check['outcome'].upper()}")
                    break
                
                # Enemy attack
                enemy_attack = combat_system.resolve_enemy_attack(f"test_{i}_{char.name}")
                rounds_played += 1
                
                if enemy_attack.get("hit"):
                    print(f"    Round {rounds_played}: Enemy hits for {enemy_attack['damage']} damage "
                          f"(Player HP: {enemy_attack['target_hp']})")
                else:
                    print(f"    Round {rounds_played}: Enemy misses")
                
                # Increment round
                combat_system.increment_round(f"test_{i}_{char.name}")
            
            # Check final state
            final_check = combat_system.check_victory(f"test_{i}_{char.name}")
            if not final_check.get("ended", False):
                print(f"    Combat did not end after {max_rounds} rounds")


def test_critical_hits():
    """Test critical hit mechanics"""
    print("\n" + "="*60)
    print("CRITICAL HIT TESTS")
    print("="*60)
    
    combat_system = CombatSystem()
    
    char = Character(
        name="Test Hero",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10}
    )
    
    monsters = Monster.all()
    if not monsters:
        print("No monsters found!")
        return
    
    monster = monsters[0]
    monster_instance = MonsterInstance(
        monster_id=monster.id,
        current_hp=monster.hp * 2,  # Extra HP to survive crits
        name=monster.name
    )
    
    combat_system.start_combat("crit_test", char, monster_instance)
    
    print(f"\nTesting critical hits with {char.name} vs {monster.name}:")
    
    # Simulate many attacks to see critical hits
    crit_count = 0
    fumble_count = 0
    hit_count = 0
    miss_count = 0
    
    for i in range(100):
        # Reset enemy HP
        combat = combat_system.active_combats["crit_test"]
        combat.enemy.hp = combat.enemy.max_hp
        
        attack_result = combat_system.resolve_player_attack("crit_test")
        
        if attack_result.get("critical_hit"):
            crit_count += 1
            print(f"  Attack {i+1}: CRITICAL HIT! {attack_result['damage']} damage "
                  f"(+{attack_result.get('critical_hit_damage', 0)} from crit)")
        elif attack_result.get("critical_fumble"):
            fumble_count += 1
            print(f"  Attack {i+1}: CRITICAL FUMBLE!")
        elif attack_result.get("hit"):
            hit_count += 1
        else:
            miss_count += 1
    
    print(f"\nSummary over 100 attacks:")
    print(f"  Critical hits: {crit_count} ({crit_count}%)")
    print(f"  Critical fumbles: {fumble_count} ({fumble_count}%)")
    print(f"  Regular hits: {hit_count} ({hit_count}%)")
    print(f"  Misses: {miss_count} ({miss_count}%)")


def test_flee_mechanics():
    """Test flee mechanics"""
    print("\n" + "="*60)
    print("FLEE MECHANICS TESTS")
    print("="*60)
    
    combat_system = CombatSystem()
    
    char = Character(
        name="Swift Runner",
        race="Human",
        classs="Rogue",
        level=1,
        abilities={"STR": 10, "DEX": 16, "CON": 12, "INT": 12, "WIS": 10, "CHA": 10}
    )
    
    monsters = Monster.all()
    if not monsters:
        print("No monsters found!")
        return
    
    monster = monsters[0]
    monster_instance = MonsterInstance(
        monster_id=monster.id,
        current_hp=monster.hp,
        name=monster.name
    )
    
    combat_system.start_combat("flee_test", char, monster_instance)
    
    print(f"\nTesting flee attempts with {char.name} vs {monster.name}:")
    
    flee_successes = 0
    flee_failures = 0
    
    for i in range(50):
        # Reset combat state
        combat = combat_system.active_combats["flee_test"]
        combat.player.hp = combat.player.max_hp
        
        flee_result = combat_system.attempt_flee("flee_test", char, combat.enemy)
        
        if flee_result["success"]:
            flee_successes += 1
            print(f"  Attempt {i+1}: SUCCESS (rolled {flee_result['athletics_total']} vs DC {flee_result['dc']})")
        else:
            flee_failures += 1
            print(f"  Attempt {i+1}: FAILURE (rolled {flee_result['athletics_total']} vs DC {flee_result['dc']})")
        
        # Re-start combat if it ended
        if "flee_test" not in combat_system.active_combats:
            combat_system.start_combat("flee_test", char, monster_instance)
    
    print(f"\nSummary over 50 attempts:")
    print(f"  Successes: {flee_successes} ({flee_successes * 2}%)")
    print(f"  Failures: {flee_failures} ({flee_failures * 2}%)")


def run_all_tests():
    """Run all combat system tests"""
    print("\n" + "="*60)
    print("RUNNING COMBAT SYSTEM TESTS")
    print("="*60)
    
    test_combat_balance()
    test_critical_hits()
    test_flee_mechanics()
    
    print("\n" + "="*60)
    print("ALL TESTS COMPLETE")
    print("="*60)


if __name__ == "__main__":
    run_all_tests()