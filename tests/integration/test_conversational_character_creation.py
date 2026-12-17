"""
Tests for Conversational Character Creation using Draft Object Agentic Loop.

Tests the new conversational approach that replaces the rigid state machine
with a gentle, iterative conversation where the DM helps the player express
their character concept without forcing them to learn D&D mechanics upfront.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch
import json

# Add dj2 to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from world.narrative_system import NarrativeSystem
from world.character_draft import CharacterDraft
from world import dnd_data


class TestConversationalCharacterCreation:
    """Tests for the Draft Object Agentic Loop conversational flow"""

    def setup_method(self):
        """Set up test fixtures"""
        self.ai_system = Mock()
        self.world_controller = Mock()
        self.world_controller.character_manager = Mock()
        self.world_controller.character_manager.add_character = Mock()
        
        self.narrative_system = NarrativeSystem(self.world_controller, self.ai_system)

    def _mock_llm_response(self, player_message, current_draft=None):
        """Mock LLM response for conversational flow"""
        # Simulate different player messages with appropriate responses
        if "hero" in player_message.lower() and "sword" in player_message.lower():
            return {
                "updated_draft": {
                    "name": None,
                    "race": None,
                    "class": None,
                    "background": None,
                    "abilities": {},
                    "concept": {
                        "defining": ["STR"],
                        "important": [],
                        "supporting": [],
                        "weaknesses": []
                    },
                    "aspirations": ["hero", "big sword"],
                    "confirmed": False
                },
                "dm_response": "A hero with a big sword — that's classic! Heroes who wield great weapons are usually strong and capable in combat. Does that sound right? Or do you imagine more of a skilled warrior who's quick with a blade?"
            }
        elif "don't understand" in player_message.lower():
            return {
                "updated_draft": {
                    "name": None,
                    "race": None,
                    "class": None,
                    "background": None,
                    "abilities": {},
                    "concept": {
                        "defining": [],
                        "important": [],
                        "supporting": [],
                        "weaknesses": []
                    },
                    "confirmed": False
                },
                "dm_response": "Of course! Let me ask you some questions instead. When you imagine your character, do they solve problems by fighting, talking, or sneaking?"
            }
        elif "fighting" in player_message.lower():
            return {
                "updated_draft": {
                    "name": None,
                    "race": None,
                    "class": None,
                    "background": None,
                    "abilities": {},
                    "concept": {
                        "defining": ["STR"],
                        "important": [],
                        "supporting": [],
                        "weaknesses": []
                    },
                    "confirmed": False
                },
                "dm_response": "Got it. Fighting it is. Do they fight with brute force and big weapons, or with precision and speed?"
            }
        else:
            # Generic response for other inputs
            return {
                "updated_draft": {
                    "name": None,
                    "race": None,
                    "class": None,
                    "background": None,
                    "abilities": {},
                    "concept": {
                        "defining": [],
                        "important": [],
                        "supporting": [],
                        "weaknesses": []
                    },
                    "confirmed": False
                },
                "dm_response": "I'm listening. Tell me more about what you're imagining for your character."
            }

    def test_basic_conversational_flow(self):
        """Test basic conversational character creation"""
        # Mock LLM responses
        self.ai_system.generate_structured_data.side_effect = [
            self._mock_llm_response("I want to be a hero with a big sword"),
            self._mock_llm_response("I don't understand"),
            self._mock_llm_response("Fighting")
        ]

        # Start conversation
        creation_state = None
        result = self.narrative_system.guide_character_creation_conversational(
            "test_player", 
            "I want to be a hero with a big sword",
            creation_state
        )
        creation_state = result["new_state"]

        # Verify response structure
        assert "responses" in result
        assert len(result["responses"]) == 1
        assert result["responses"][0].speaker == "DM"
        assert "hero" in result["responses"][0].content.lower() or "sword" in result["responses"][0].content.lower()

        # Verify draft was updated
        assert creation_state["draft"]["concept"]["defining"] == ["STR"]
        assert "hero" in creation_state["draft"]["aspirations"]

        # Continue conversation
        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "I don't understand",
            creation_state
        )
        creation_state = result["new_state"]

        assert "fighting" in result["responses"][0].content.lower() or "talking" in result["responses"][0].content.lower()

        # Final response
        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "Fighting",
            creation_state
        )

        assert "brute force" in result["responses"][0].content.lower() or "precision" in result["responses"][0].content.lower()

    def test_validation_safety_net(self):
        """Test that invalid LLM responses are caught and nullified"""
        # Mock LLM returning invalid race/class
        invalid_response = {
            "updated_draft": {
                "name": "Test",
                "race": "InvalidRace",  # Not in dnd_data
                "class": "InvalidClass",  # Not in dnd_data
                "abilities": {"INVALID": 15},  # Invalid ability
                "concept": {
                    "defining": [],
                    "important": [],
                    "supporting": [],
                    "weaknesses": []
                },
                "confirmed": False
            },
            "dm_response": "Here's your character!"
        }
        
        self.ai_system.generate_structured_data.return_value = invalid_response

        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "Create a character for me",
            None
        )

        # Should nullify invalid fields
        creation_state = result["new_state"]
        draft_dict = creation_state["draft"]

        assert draft_dict["race"] is None
        assert draft_dict["class"] is None
        assert "INVALID" not in draft_dict["abilities"]

        # Should include clarification message
        assert "clarify" in result["responses"][0].content.lower() or "issues" in result["responses"][0].content.lower()

    def test_draft_persistence(self):
        """Test that draft state persists across conversation turns"""
        # First turn - establish some concept
        first_response = {
            "updated_draft": {
                "name": "TestHero",
                "race": None,
                "class": None,
                "abilities": {},
                "concept": {
                    "defining": ["STR"],
                    "important": [],
                    "supporting": [],
                    "weaknesses": []
                },
                "aspirations": ["prove myself"],
                "confirmed": False
            },
            "dm_response": "A strong hero looking to prove themselves. Does that sound right?"
        }

        self.ai_system.generate_structured_data.return_value = first_response

        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "I want to be strong",
            None
        )

        creation_state = result["new_state"]
        assert creation_state["draft"]["name"] == "TestHero"
        assert creation_state["draft"]["concept"]["defining"] == ["STR"]

        # Second turn - should maintain previous state
        second_response = {
            "updated_draft": {
                "name": "TestHero",  # Should persist
                "race": "Human",
                "class": None,
                "abilities": {},
                "concept": {
                    "defining": ["STR"],  # Should persist
                    "important": [],
                    "supporting": [],
                    "weaknesses": []
                },
                "aspirations": ["prove myself"],  # Should persist
                "confirmed": False
            },
            "dm_response": "Great! A human warrior. What kind of fighting style do they prefer?"
        }

        self.ai_system.generate_structured_data.return_value = second_response

        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "I want to be human",
            creation_state
        )

        creation_state = result["new_state"]
        assert creation_state["draft"]["name"] == "TestHero"
        assert creation_state["draft"]["concept"]["defining"] == ["STR"]
        assert creation_state["draft"]["aspirations"] == ["prove myself"]

    def test_conversation_history_tracking(self):
        """Test that conversation history is tracked"""
        self.ai_system.generate_structured_data.return_value = {
            "updated_draft": {
                "name": None,
                "race": None,
                "class": None,
                "abilities": {},
                "concept": {
                    "defining": [],
                    "important": [],
                    "supporting": [],
                    "weaknesses": []
                },
                "confirmed": False
            },
            "dm_response": "Tell me about your character concept."
        }

        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "I want to make a character",
            None
        )

        creation_state = result["new_state"]
        
        # Should have conversation history
        assert "conversation" in creation_state
        assert len(creation_state["conversation"]) >= 2
        
        # Should have player message and DM response
        conversation = creation_state["conversation"]
        assert any(role == "player" for role, _ in conversation)
        assert any(role == "dm" for role, _ in conversation)

    def test_llm_error_handling(self):
        """Test graceful handling when LLM fails"""
        # Mock LLM failure
        self.ai_system.generate_structured_data.side_effect = Exception("LLM connection failed")

        result = self.narrative_system.guide_character_creation_conversational(
            "test_player",
            "I want to be a hero",
            None
        )

        # Should return fallback response
        assert "responses" in result
        assert len(result["responses"]) == 1
        assert "step by step" in result["responses"][0].content.lower() or "imagining" in result["responses"][0].content.lower()

        # Should not crash
        assert "new_state" in result


class TestCharacterDraftValidation:
    """Tests for CharacterDraft validation logic"""

    def test_valid_draft(self):
        """Test validation of a valid draft"""
        draft = CharacterDraft()
        draft.name = "TestHero"
        draft.race = dnd_data.get_race_list()[0]  # Use first valid race
        draft.class_name = dnd_data.get_class_list()[0]  # Use first valid class
        draft.abilities = {"STR": 15, "DEX": 14}

        errors = draft.validate(dnd_data)
        assert len(errors) == 0

    def test_invalid_race(self):
        """Test validation catches invalid race"""
        draft = CharacterDraft()
        draft.race = "InvalidRace"

        errors = draft.validate(dnd_data)
        assert len(errors) > 0
        assert any("race" in error.lower() for error in errors)

    def test_invalid_class(self):
        """Test validation catches invalid class"""
        draft = CharacterDraft()
        draft.class_name = "InvalidClass"

        errors = draft.validate(dnd_data)
        assert len(errors) > 0
        assert any("class" in error.lower() for error in errors)

    def test_invalid_ability(self):
        """Test validation catches invalid ability"""
        draft = CharacterDraft()
        draft.abilities = {"INVALID": 15}

        errors = draft.validate(dnd_data)
        assert len(errors) > 0
        assert any("ability" in error.lower() for error in errors)

    def test_invalid_ability_score(self):
        """Test validation catches invalid ability score"""
        draft = CharacterDraft()
        draft.abilities = {"STR": 25}  # Out of valid range

        errors = draft.validate(dnd_data)
        assert len(errors) > 0
        assert any("score" in error.lower() or "str" in error.lower() for error in errors)

    def test_nullify_invalid_fields(self):
        """Test that nullify_invalid_fields removes invalid data"""
        draft = CharacterDraft()
        draft.race = "InvalidRace"
        draft.class_name = "InvalidClass"
        draft.abilities = {"STR": 15, "INVALID": 10, "DEX": 25}

        nullified = draft.nullify_invalid_fields(dnd_data)

        assert nullified.race is None
        assert nullified.class_name is None
        assert "INVALID" not in nullified.abilities
        assert nullified.abilities.get("STR") == 15  # Valid ability preserved
        assert "DEX" not in nullified.abilities  # Invalid score removed

    def test_to_dict_and_from_dict(self):
        """Test serialization/deserialization"""
        draft = CharacterDraft()
        draft.name = "TestHero"
        draft.race = "Human"
        draft.class_name = "Fighter"
        draft.abilities = {"STR": 15}
        draft.concept.defining = ["STR"]
        draft.aspirations = ["be a hero"]

        # Convert to dict
        draft_dict = draft.to_dict()
        assert draft_dict["name"] == "TestHero"
        assert draft_dict["class"] == "Fighter"  # Note: class_name becomes 'class' in dict
        assert draft_dict["concept"]["defining"] == ["STR"]

        # Convert back from dict
        new_draft = CharacterDraft.from_dict(draft_dict)
        assert new_draft.name == "TestHero"
        assert new_draft.class_name == "Fighter"
        assert new_draft.concept.defining == ["STR"]
        assert new_draft.aspirations == ["be a hero"]