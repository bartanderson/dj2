"""
Character Creation Integration Tests

Tests the complete character creation pipeline from user input to character creation,
including conversational flow, form-based creation, and error handling.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add dj2 to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from world.character_builder import CharacterBuilder
from world.character_generator import create_character_from_form, random_fill_all
from world.character_manager import CharacterManager
from world.narrative_system import NarrativeSystem
from world.session_system import SessionSystem
from world.character import Character
from world import dnd_data


class TestCharacterCreationIntegration:
    """Integration tests for complete character creation workflows"""

    def setup_method(self):
        """Set up test fixtures"""
        self.ai_system = Mock()
        self.ai_system.generate_structured_data.return_value = {
            "traits": "Brave and determined",
            "ideals": "Justice and protection",
            "bonds": "Family and friends", 
            "flaws": "Proud and stubborn"
        }
        self.ai_system.generate_text.return_value = "A brave adventurer seeking glory."
        
        self.character_builder = CharacterBuilder(self.ai_system)
        self.session_system = SessionSystem()
        
        # Mock world controller for narrative system
        self.world_controller = Mock()
        self.world_controller.character_manager = Mock()
        self.world_controller.character_manager.add_character = Mock()
        
        self.narrative_system = NarrativeSystem(self.world_controller, self.ai_system)

    def test_conversational_character_creation_flow(self):
        """Test complete conversational character creation flow"""
        player_id = "test_player_1"
        session_id = "test_session_1"
        
        # Initialize session
        self.session_system.get_or_create_session(session_id, player_id)
        
        # Simulate conversational flow
        creation_state = None
        
        # Welcome phase - provide name
        result = self.narrative_system.guide_character_creation(player_id, "Testhero", creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "attribute_method"
        assert creation_state["name"] == "Testhero"
        
        # Attribute method phase - choose standard array
        result = self.narrative_system.guide_character_creation(player_id, "standard", creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "attribute_assignment"
        assert creation_state["method"] == "standard"
        
        # Attribute assignment phase - assign abilities
        result = self.narrative_system.guide_character_creation(
            player_id, "STR 15, DEX 14, CON 13, INT 12, WIS 10, CHA 8", creation_state
        )
        creation_state = result["new_state"]
        assert creation_state["phase"] == "race_selection"
        assert creation_state["abilities"] == {"STR": 15, "DEX": 14, "CON": 13, "INT": 12, "WIS": 10, "CHA": 8}
        
        # Race selection phase
        race_name = dnd_data.get_race_list()[0]
        result = self.narrative_system.guide_character_creation(player_id, race_name, creation_state)
        creation_state = result["new_state"]
        
        # Handle racial choice if needed
        if creation_state and creation_state["phase"] == "racial_choice":
            spec = creation_state["pending_race"].choice_spec()
            count = spec.get("count", 1)
            racial_choices = ", ".join(spec["from"][:count])
            result = self.narrative_system.guide_character_creation(player_id, racial_choices, creation_state)
            creation_state = result["new_state"]
        
        assert creation_state["phase"] == "class_selection"
        
        # Class selection phase
        class_name = dnd_data.get_class_list()[0]
        result = self.narrative_system.guide_character_creation(player_id, class_name, creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "background_selection"
        
        # Background selection phase
        result = self.narrative_system.guide_character_creation(player_id, "Sage", creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "skill_selection"
        
        # Skill selection phase
        skills = [s.name for s in dnd_data.Skill.all()][:3]
        result = self.narrative_system.guide_character_creation(player_id, ", ".join(skills), creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "personality_development"
        
        # Personality development phase
        personality_inputs = ["brave", "justice", "family", "pride"]
        for input_text in personality_inputs:
            result = self.narrative_system.guide_character_creation(player_id, input_text, creation_state)
            creation_state = result["new_state"]
        
        assert creation_state["phase"] == "name_input"
        
        # Final name confirmation
        result = self.narrative_system.guide_character_creation(player_id, "Testhero", creation_state)
        creation_state = result["new_state"]
        
        # Character should be created and state should be None
        assert creation_state is None
        
        # Verify character was created with correct properties
        self.world_controller.character_manager.add_character.assert_called_once()
        created_character = self.world_controller.character_manager.add_character.call_args[0][0]
        
        assert created_character.name == "Testhero"
        assert created_character.race == race_name
        assert created_character.classs.name == class_name
        assert set(created_character.abilities.keys()) == {"STR", "DEX", "CON", "INT", "WIS", "CHA"}

    def test_form_based_character_creation(self):
        """Test form-based character creation"""
        # Test random fill functionality
        random_data = random_fill_all()
        assert "name" in random_data
        assert "race" in random_data
        assert "class" in random_data
        assert "ability_scores" in random_data
        
        # Get valid race and class from dnd_data
        race_name = dnd_data.get_race_list()[0]
        class_name = dnd_data.get_class_list()[0]
        
        # Handle racial choices if required
        race_obj = dnd_data.Race.get(race_name)
        racial_choices = []
        if race_obj:
            spec = race_obj.choice_spec()
            if spec:
                count = spec.get("count", 0)
                if count > 0:
                    racial_choices = spec["from"][:count]
        
        # Test form submission with valid data
        form_data = {
            "name": "FormHero",
            "race": race_name, 
            "class": class_name,
            "background": "Soldier",
            "STR": "16",
            "DEX": "14", 
            "CON": "15",
            "INT": "10",
            "WIS": "12",
            "CHA": "11",
            "racial_choice": ", ".join(racial_choices) if racial_choices else "",
            "player_id": "test_player_form"
        }
        
        result = create_character_from_form(form_data, self.character_builder)
        assert result["success"] is True
        assert result["character"].name == "FormHero"
        assert result["character"].race == race_name
        assert result["character"].classs.name == class_name

    def test_character_creation_error_handling(self):
        """Test error handling in character creation"""
        # Test missing required fields
        incomplete_form = {
            "name": "Incomplete",
            # missing race and class
        }
        
        result = create_character_from_form(incomplete_form, self.character_builder)
        assert result["success"] is False
        assert "Missing race" in result["errors"]
        assert "Missing class" in result["errors"]
        
        # Test invalid ability scores
        invalid_abilities_form = {
            "name": "InvalidAbilities",
            "race": "Human",
            "class": "Fighter", 
            "STR": "20",  # Out of range
            "DEX": "14",
            "CON": "15", 
            "INT": "10",
            "WIS": "12",
            "CHA": "11"
        }
        
        result = create_character_from_form(invalid_abilities_form, self.character_builder)
        assert result["success"] is False
        assert any("out of range" in error for error in result["errors"])
        
        # Test invalid race/class
        invalid_race_form = {
            "name": "InvalidRace",
            "race": "NonExistentRace",
            "class": "Fighter",
            "STR": "16",
            "DEX": "14", 
            "CON": "15",
            "INT": "10",
            "WIS": "12",
            "CHA": "11"
        }
        
        result = create_character_from_form(invalid_race_form, self.character_builder)
        assert result["success"] is False
        assert any("Invalid race" in error for error in result["errors"])

    def test_character_creation_with_ai_failure(self):
        """Test character creation when AI services fail"""
        # Mock AI failure
        self.ai_system.generate_structured_data.side_effect = Exception("AI service unavailable")
        self.ai_system.generate_text.side_effect = Exception("AI service unavailable")
        
        # Get valid race and class from dnd_data
        race_name = dnd_data.get_race_list()[0]
        class_name = dnd_data.get_class_list()[0]
        
        # Handle racial choices if required
        race_obj = dnd_data.Race.get(race_name)
        racial_choices = []
        if race_obj:
            spec = race_obj.choice_spec()
            if spec:
                count = spec.get("count", 0)
                if count > 0:
                    racial_choices = spec["from"][:count]
        
        # Should still be able to create character without AI enhancements
        form_data = {
            "name": "NoAIHero",
            "race": race_name,
            "class": class_name,
            "background": "Soldier",
            "STR": "16",
            "DEX": "14",
            "CON": "15", 
            "INT": "10",
            "WIS": "12",
            "CHA": "11",
            "racial_choice": ", ".join(racial_choices) if racial_choices else "",
            "player_id": "test_player_no_ai"
        }
        
        result = create_character_from_form(form_data, self.character_builder)
        assert result["success"] is True
        assert result["character"].name == "NoAIHero"
        
        # AI personality should be empty/default when AI fails
        assert result["character"].ai_personality["traits"] == ""

    def test_character_persistence_integration(self):
        """Test character persistence through CharacterManager"""
        # Get valid race and class from dnd_data
        race_name = dnd_data.get_race_list()[0]
        class_name = dnd_data.get_class_list()[0]
        
        # Handle racial choices if required
        race_obj = dnd_data.Race.get(race_name)
        racial_choices = []
        if race_obj:
            spec = race_obj.choice_spec()
            if spec:
                count = spec.get("count", 0)
                if count > 0:
                    racial_choices = spec["from"][:count]
        
        # Create a character
        char_data = {
            "name": "PersistentHero",
            "race": race_name,
            "class": class_name,
            "background": "Soldier", 
            "abilities": {"STR": 16, "DEX": 14, "CON": 15, "INT": 10, "WIS": 12, "CHA": 11},
            "skill_proficiencies": ["Athletics", "Intimidation"],
            "racial_choice": racial_choices,
            "player_id": "test_player_persist"
        }
        
        character = self.character_builder._create_character_impl("test_player_persist", char_data)
        
        # Mock database operations
        with patch.object(CharacterManager, '_save_character_to_db') as mock_save:
            character_manager = CharacterManager(self.character_builder)
            character_manager.add_character(character)
            
            # Verify character was saved
            mock_save.assert_called_once_with(character)
            
            # Verify character is in memory
            assert character.id in character_manager.characters
            assert character_manager.get_character(character.id) == character

    def test_conversational_flow_error_recovery(self):
        """Test error recovery in conversational character creation"""
        player_id = "test_player_recovery"
        
        # Start with invalid input
        creation_state = None
        
        # Welcome phase with empty message
        result = self.narrative_system.guide_character_creation(player_id, "", creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "welcome"
        
        # Provide valid name
        result = self.narrative_system.guide_character_creation(player_id, "RecoveryHero", creation_state)
        creation_state = result["new_state"]
        assert creation_state["phase"] == "attribute_method"
        
        # Test invalid attribute method - should default to standard
        result = self.narrative_system.guide_character_creation(player_id, "invalid_method", creation_state)
        creation_state = result["new_state"]
        # Should handle gracefully and move to attribute_assignment with standard method
        assert creation_state["phase"] == "attribute_assignment"
        assert creation_state["method"] == "standard"


class TestCharacterCreationEdgeCases:
    """Test edge cases and boundary conditions"""

    def setup_method(self):
        """Set up test fixtures"""
        self.ai_system = Mock()
        self.character_builder = CharacterBuilder(self.ai_system)

    def test_minimum_valid_character(self):
        """Test creating character with minimum valid data"""
        # Get valid race and class from dnd_data
        race_name = dnd_data.get_race_list()[0]
        class_name = dnd_data.get_class_list()[0]
        
        # Handle racial choices if required
        race_obj = dnd_data.Race.get(race_name)
        racial_choices = []
        if race_obj:
            spec = race_obj.choice_spec()
            if spec:
                count = spec.get("count", 0)
                if count > 0:
                    racial_choices = spec["from"][:count]
        
        minimal_char_data = {
            "name": "MinHero",
            "race": race_name, 
            "class": class_name,
            "abilities": {"STR": 3, "DEX": 3, "CON": 3, "INT": 3, "WIS": 3, "CHA": 3},  # Minimum scores
            "racial_choice": racial_choices
        }
        
        character = self.character_builder._create_character_impl("test_player", minimal_char_data)
        assert character.name == "MinHero"
        assert character.race == race_name
        assert character.classs.name == class_name

    def test_maximum_valid_character(self):
        """Test creating character with maximum valid data"""
        # Get valid race and class from dnd_data
        race_name = dnd_data.get_race_list()[0]
        class_name = dnd_data.get_class_list()[0]
        
        # Handle racial choices if required
        race_obj = dnd_data.Race.get(race_name)
        racial_choices = []
        if race_obj:
            spec = race_obj.choice_spec()
            if spec:
                count = spec.get("count", 0)
                if count > 0:
                    racial_choices = spec["from"][:count]
        
        max_char_data = {
            "name": "MaxHero",
            "race": race_name,
            "class": class_name, 
            "abilities": {"STR": 18, "DEX": 18, "CON": 18, "INT": 18, "WIS": 18, "CHA": 18},  # Maximum scores
            "racial_choice": racial_choices
        }
        
        character = self.character_builder._create_character_impl("test_player", max_char_data)
        assert character.name == "MaxHero"
        assert all(score >= 18 for score in character.abilities.values())

    def test_all_races_class_combinations(self):
        """Test that all race/class combinations work"""
        races = dnd_data.get_race_list()
        classes = dnd_data.get_class_list()
        
        # Test a sample of combinations
        for race in races[:3]:  # Test first 3 races
            for class_name in classes[:3]:  # Test first 3 classes
                # Handle racial choices if required
                race_obj = dnd_data.Race.get(race)
                racial_choices = []
                if race_obj:
                    spec = race_obj.choice_spec()
                    if spec:
                        count = spec.get("count", 0)
                        if count > 0:
                            racial_choices = spec["from"][:count]
                
                char_data = {
                    "name": f"{race}_{class_name}_Hero",
                    "race": race,
                    "class": class_name,
                    "abilities": {"STR": 10, "DEX": 10, "CON": 10, "INT": 10, "WIS": 10, "CHA": 10},
                    "racial_choice": racial_choices
                }
                
                try:
                    character = self.character_builder._create_character_impl("test_player", char_data)
                    assert character.race == race
                    assert character.classs.name == class_name
                except Exception as e:
                    pytest.fail(f"Failed to create {race} {class_name}: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])