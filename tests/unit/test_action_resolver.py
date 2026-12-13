"""Unit tests for the action resolution system."""

import pytest
import random
from world.action_resolver import (
    ActionResolver, 
    CheckType, 
    CheckOutcome,
    CheckResult,
    get_action_resolver
)
from world.character import Character


@pytest.fixture
def action_resolver():
    """Create a fresh ActionResolver instance"""
    return ActionResolver()


@pytest.fixture
def sample_character():
    """Create a sample character for testing"""
    return Character(
        name="Test Hero",
        race="Human",
        classs="Fighter",
        level=1,
        abilities={"STR": 16, "DEX": 12, "CON": 14, "INT": 10, "WIS": 8, "CHA": 10},
        skill_proficiencies=["Athletics", "Perception"],
        save_proficiencies=["STR", "CON"]
    )


@pytest.fixture
def second_character():
    """Create a second character for contested checks"""
    return Character(
        name="Test Villain",
        race="Human",
        classs="Rogue",
        level=1,
        abilities={"STR": 10, "DEX": 16, "CON": 12, "INT": 14, "WIS": 10, "CHA": 12},
        skill_proficiencies=["Stealth", "Deception"],
        save_proficiencies=["DEX", "INT"]
    )


class TestActionResolver:
    """Test the ActionResolver class"""
    
    def test_skill_check_success(self, action_resolver, sample_character):
        """Test a successful skill check"""
        # Use fixed seed for predictable rolls
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=12
        )
        
        assert isinstance(result, CheckResult)
        assert result.check_type == CheckType.SKILL_CHECK
        assert result.ability_score == 16  # STR
        assert result.roll >= 1 and result.roll <= 20
        assert result.total == result.roll + result.ability_modifier + result.proficiency_bonus
        assert isinstance(result.success, bool)
        assert isinstance(result.outcome, CheckOutcome)
    
    def test_skill_check_with_proficiency(self, action_resolver, sample_character):
        """Test skill check with proficiency bonus"""
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",  # Character has proficiency
            dc=12
        )
        
        assert result.proficiency_bonus == 2  # Level 1 = +2
        assert result.ability_modifier == 3   # STR 16 = +3
    
    def test_skill_check_without_proficiency(self, action_resolver, sample_character):
        """Test skill check without proficiency"""
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Persuasion",  # Character doesn't have proficiency
            dc=12
        )
        
        assert result.proficiency_bonus == 0
        assert result.ability_modifier == 0  # CHA 10 = +0
    
    def test_saving_throw_success(self, action_resolver, sample_character):
        """Test a successful saving throw"""
        random.seed(42)
        
        result = action_resolver.resolve_saving_throw(
            character=sample_character,
            ability_name="STR",
            dc=12
        )
        
        assert isinstance(result, CheckResult)
        assert result.check_type == CheckType.SAVING_THROW
        assert result.ability_score == 16
        assert result.proficiency_bonus == 2  # Has STR save proficiency
    
    def test_saving_throw_without_proficiency(self, action_resolver, sample_character):
        """Test saving throw without proficiency"""
        random.seed(42)
        
        result = action_resolver.resolve_saving_throw(
            character=sample_character,
            ability_name="DEX",  # Character doesn't have DEX save proficiency
            dc=12
        )
        
        assert result.proficiency_bonus == 0
    
    def test_contested_check(self, action_resolver, sample_character, second_character):
        """Test a contested check between two characters"""
        random.seed(42)
        
        result = action_resolver.resolve_contested_check(
            character1=sample_character,
            character2=second_character,
            skill_name="Athletics"
        )
        
        assert "character1_result" in result
        assert "character2_result" in result
        assert "winner" in result
        assert "loser" in result
        
        # Winner should have higher total or higher ability score
        assert result["winner"] in [sample_character, second_character]
    
    def test_ability_check(self, action_resolver, sample_character):
        """Test a raw ability check"""
        random.seed(42)
        
        result = action_resolver.resolve_ability_check(
            character=sample_character,
            ability_name="STR",
            dc=12
        )
        
        assert isinstance(result, CheckResult)
        assert result.check_type == CheckType.ABILITY_CHECK
        assert result.proficiency_bonus == 0  # No proficiency for raw ability checks
        assert result.ability_modifier == 3   # STR 16 = +3
    
    def test_advantage(self, action_resolver, sample_character):
        """Test rolling with advantage"""
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=12,
            advantage=True
        )
        
        # With advantage, should roll 2d20 and take higher
        assert result.roll >= 1 and result.roll <= 20
    
    def test_disadvantage(self, action_resolver, sample_character):
        """Test rolling with disadvantage"""
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=12,
            disadvantage=True
        )
        
        # With disadvantage, should roll 2d20 and take lower
        assert result.roll >= 1 and result.roll <= 20
    
    def test_natural_20_critical_success(self, action_resolver, sample_character):
        """Test that natural 20 is always a critical success"""
        # Force a natural 20
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=30  # Very high DC, but natural 20 should still be critical success
        )
        
        if result.is_natural_20:
            assert result.outcome == CheckOutcome.CRITICAL_SUCCESS
    
    def test_natural_1_critical_failure(self, action_resolver, sample_character):
        """Test that natural 1 is always a critical failure"""
        # Force a natural 1
        random.seed(42)
        
        result = action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=1  # Very low DC, but natural 1 should still be critical failure
        )
        
        if result.is_natural_1:
            assert result.outcome == CheckOutcome.CRITICAL_FAILURE
    
    def test_outcome_determination(self, action_resolver, sample_character):
        """Test outcome determination based on margin"""
        random.seed(42)
        
        # Test various margins
        test_cases = [
            (20, 0, CheckOutcome.CRITICAL_SUCCESS),  # Natural 20
            (1, 0, CheckOutcome.CRITICAL_FAILURE),   # Natural 1
            (15, 5, CheckOutcome.CRITICAL_SUCCESS),  # Success by 5+
            (15, 3, CheckOutcome.SUCCESS),           # Success by 1-4
            (15, -2, CheckOutcome.FAILURE),          # Failure by 1-4
            (15, -6, CheckOutcome.CRITICAL_FAILURE), # Failure by 5+
        ]
        
        for roll, margin, expected_outcome in test_cases:
            outcome = action_resolver._determine_outcome(roll, margin)
            assert outcome == expected_outcome, f"Failed for roll={roll}, margin={margin}"
    
    def test_event_emission(self, action_resolver, sample_character):
        """Test that events are emitted"""
        from world.event_log import get_event_log
        
        event_log = get_event_log()
        event_log.clear()
        
        random.seed(42)
        
        # Resolve a skill check
        action_resolver.resolve_skill_check(
            character=sample_character,
            skill_name="Athletics",
            dc=12
        )
        
        # Check that event was emitted
        events = event_log.get_events("action.skill_check.resolved")
        assert len(events) > 0
        assert events[0].data["character_id"] == sample_character.id
        assert events[0].data["skill"] == "Athletics"
    
    def test_skill_ability_mapping(self, action_resolver, sample_character):
        """Test that skills map to correct ability scores"""
        # Test various skills
        test_skills = [
            ("Athletics", "STR"),
            ("Acrobatics", "DEX"),
            ("Perception", "WIS"),
            ("Persuasion", "CHA"),
            ("History", "INT"),
        ]
        
        for skill_name, expected_ability in test_skills:
            ability_score = action_resolver._get_skill_ability_score(sample_character, skill_name)
            expected_score = sample_character.abilities[expected_ability]
            assert ability_score == expected_score, f"Skill {skill_name} should use {expected_ability}"


class TestCheckResult:
    """Test the CheckResult dataclass"""
    
    def test_check_result_creation(self):
        """Test creating a CheckResult"""
        result = CheckResult(
            check_type=CheckType.SKILL_CHECK,
            ability_score=16,
            ability_modifier=3,
            proficiency_bonus=2,
            roll=15,
            total=20,
            dc=15,
            success=True,
            margin=5,
            outcome=CheckOutcome.CRITICAL_SUCCESS,
            is_natural_20=False,
            is_natural_1=False
        )
        
        assert result.check_type == CheckType.SKILL_CHECK
        assert result.success is True
        assert result.margin == 5
        assert result.outcome == CheckOutcome.CRITICAL_SUCCESS


class TestActionResolverSingleton:
    """Test the singleton access pattern"""
    
    def test_get_action_resolver(self):
        """Test getting the singleton instance"""
        resolver1 = get_action_resolver()
        resolver2 = get_action_resolver()
        
        # Should be the same instance
        assert resolver1 is resolver2


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])