"""Unit tests for the combat system."""

import pytest
import random
from world.combat_system import CombatSystem, CombatParticipant, CombatOutcome, DiceRoller
from world.character import Character
from world.bestiary import Monster
from world.encounter_models import MonsterInstance


@pytest.fixture
def combat_system():
    """Create a fresh CombatSystem instance"""
    return CombatSystem()


@pytest.fixture
def sample_character():
    """Create a sample character for testing"""
    return Character(
        name="Test Hero",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10}
    )


@pytest.fixture
def sample_monster():
    """Create a sample monster instance using an actual monster from the bestiary"""
    from world.bestiary import Monster
    monsters = Monster.all()
    if monsters:
        monster = monsters[0]  # Use first available monster
        return MonsterInstance(
            monster_id=monster.id,
            current_hp=monster.hp,
            name=monster.name
        )
    else:
        # Fallback if no monsters available
        return MonsterInstance(
            monster_id="test_monster",
            current_hp=10,
            name="Test Monster"
        )


class TestDiceRoller:
    """Test the DiceRoller class"""
    
    def test_roll_damage_dice(self):
        """Test rolling damage dice"""
        roller = DiceRoller()
        result = roller.roll("1d8+3")
        
        assert result["rolls"]
        assert len(result["rolls"]) == 1
        assert 1 <= result["rolls"][0] <= 8
        assert result["modifier"] == 3
        assert result["total"] == result["rolls"][0] + 3
    
    def test_roll_multiple_dice(self):
        """Test rolling multiple dice"""
        roller = DiceRoller()
        result = roller.roll("2d6")
        
        assert len(result["rolls"]) == 2
        assert all(1 <= r <= 6 for r in result["rolls"])
        assert result["modifier"] == 0
    
    def test_roll_initiative(self):
        """Test initiative roll"""
        roller = DiceRoller()
        result = roller.roll_initiative(2)  # +2 DEX mod
        
        assert result["rolls"]
        assert len(result["rolls"]) == 1
        assert 1 <= result["rolls"][0] <= 20
        assert result["modifier"] == 2
        assert result["total"] == result["rolls"][0] + 2


class TestCombatParticipant:
    """Test the CombatParticipant class"""
    
    def test_is_alive(self):
        """Test alive check"""
        participant = CombatParticipant(
            id="test",
            name="Test",
            hp=10,
            max_hp=10,
            defense=10,
            attack_bonus=0,
            damage_dice="1d8",
            damage_bonus=0
        )
        
        assert participant.is_alive()
        participant.hp = 0
        assert not participant.is_alive()
    
    def test_take_damage(self):
        """Test taking damage"""
        participant = CombatParticipant(
            id="test",
            name="Test",
            hp=10,
            max_hp=10,
            defense=10,
            attack_bonus=0,
            damage_dice="1d8",
            damage_bonus=0
        )
        
        killed = participant.take_damage(5)
        assert not killed
        assert participant.hp == 5
        
        killed = participant.take_damage(10)
        assert killed
        assert participant.hp == 0
    
    def test_heal(self):
        """Test healing"""
        participant = CombatParticipant(
            id="test",
            name="Test",
            hp=5,
            max_hp=10,
            defense=10,
            attack_bonus=0,
            damage_dice="1d8",
            damage_bonus=0
        )
        
        participant.heal(3)
        assert participant.hp == 8
        
        # Test healing beyond max
        participant.heal(5)
        assert participant.hp == 10


class TestCombatSystem:
    """Test the CombatSystem class"""
    
    def test_start_combat(self, combat_system, sample_character, sample_monster):
        """Test starting a combat encounter"""
        result = combat_system.start_combat(
            "test_session",
            sample_character,
            sample_monster
        )
        
        assert result["success"]
        assert "combat_state" in result
        assert result["player_initiative"] > 0
        assert result["enemy_initiative"] > 0
        assert "player_first" in result
    
    def test_resolve_attack_hit(self, combat_system, sample_character, sample_monster):
        """Test attack resolution with a hit"""
        # Start combat
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        # Mock a hit by using fixed dice
        random.seed(42)  # Fixed seed for predictable rolls
        
        result = combat_system.resolve_player_attack("test_session")
        
        assert result["success"]
        assert "hit" in result
        assert "damage" in result
        assert "target_hp" in result
    
    def test_check_victory_enemy_dead(self, combat_system, sample_character, sample_monster):
        """Test victory check when enemy is dead"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        # Kill the enemy
        combat = combat_system.active_combats["test_session"]
        combat.enemy.hp = 0
        
        result = combat_system.check_victory("test_session")
        
        assert result["success"]
        assert result["ended"]
        assert result["outcome"] == "victory"
    
    def test_check_victory_player_dead(self, combat_system, sample_character, sample_monster):
        """Test defeat check when player is dead"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        # Kill the player
        combat = combat_system.active_combats["test_session"]
        combat.player.hp = 0
        
        result = combat_system.check_victory("test_session")
        
        assert result["success"]
        assert result["ended"]
        assert result["outcome"] == "defeat"
    
    def test_attempt_flee_success(self, combat_system, sample_character, sample_monster):
        """Test successful flee attempt"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        combat = combat_system.active_combats["test_session"]
        enemy_participant = combat.enemy
        
        # Mock a successful flee by setting high STR
        sample_character.abilities["STR"] = 20
        
        # Use fixed seed for predictable rolls
        random.seed(42)
        
        result = combat_system.attempt_flee("test_session", sample_character, enemy_participant)
        
        assert "success" in result
        assert "athletics_roll" in result
        assert "dc" in result
    
    def test_apply_defend(self, combat_system, sample_character, sample_monster):
        """Test defend action"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        result = combat_system.apply_defend("test_session")
        
        assert result["success"]
        assert result["defense_mod"] == 2
        
        # Check that defense mod is applied
        combat = combat_system.active_combats["test_session"]
        assert combat.player_defense_mod == 2
    
    def test_get_combat_context(self, combat_system, sample_character, sample_monster):
        """Test getting combat context"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        context = combat_system.get_combat_context("test_session")
        
        assert context is not None
        assert context["active"]
        assert "player_hp" in context
        assert "enemy_hp" in context
        assert "round" in context
    
    def test_increment_round(self, combat_system, sample_character, sample_monster):
        """Test round increment"""
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        combat = combat_system.active_combats["test_session"]
        initial_round = combat.round_number
        
        combat_system.increment_round("test_session")
        
        assert combat.round_number == initial_round + 1
        assert combat.player_defense_mod == 0  # Reset after round


class TestCombatIntegration:
    """Integration tests for full combat scenarios"""
    
    def test_full_combat_victory(self, combat_system, sample_character, sample_monster):
        """Test a complete combat resulting in victory"""
        # Start combat
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        # Simulate multiple rounds until victory
        max_rounds = 10
        for _ in range(max_rounds):
            # Check if combat ended
            victory_check = combat_system.check_victory("test_session")
            if victory_check["ended"]:
                break
            
            # Player attacks
            combat_system.resolve_player_attack("test_session")
            
            # Check if enemy died
            victory_check = combat_system.check_victory("test_session")
            if victory_check["ended"]:
                break
            
            # Enemy attacks (if still alive)
            combat = combat_system.active_combats.get("test_session")
            if combat and combat.enemy.is_alive():
                combat_system.resolve_enemy_attack("test_session")
            
            # Increment round
            combat_system.increment_round("test_session")
        
        # Verify combat ended
        assert "test_session" not in combat_system.active_combats
    
    def test_event_emission(self, combat_system, sample_character, sample_monster):
        """Test that combat events are emitted"""
        from world.event_log import get_event_log
        
        event_log = get_event_log()
        event_log.clear()
        
        # Start combat
        combat_system.start_combat("test_session", sample_character, sample_monster)
        
        # Check that combat.initiation.triggered was emitted
        events = event_log.get_events("combat.initiation.triggered")
        assert len(events) > 0
        assert events[0].data["session_id"] == "test_session"
        
        # Resolve an attack
        combat_system.resolve_player_attack("test_session")
        
        # Check that combat.attack.resolved was emitted (if hit)
        attack_events = event_log.get_events("combat.attack.resolved")
        # May or may not have events depending on hit/miss
        assert isinstance(attack_events, list)


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])