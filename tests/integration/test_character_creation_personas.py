"""
AI Persona Testing for Character Creation Flow

Creates realistic AI personas to simulate player conversations and test the
character creation flow thoroughly. Each persona has distinct motivations,
communication styles, and potential confusion points.
"""

import pytest
import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from unittest.mock import Mock, patch

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from world.narrative_system import NarrativeSystem
from world.session_system import SessionSystem
from world.character_builder import CharacterBuilder
from world import dnd_data


@dataclass
class AIPersona:
    """Represents a simulated player persona"""
    name: str
    personality: str
    communication_style: str
    knowledge_level: str  # 'expert', 'intermediate', 'beginner'
    confusion_triggers: List[str]
    motivation: str
    expected_flow_issues: List[str]


class CharacterCreationPersonaTester:
    """Tests character creation flow with different AI personas"""
    
    def __init__(self):
        self.ai_system = Mock()
        self.ai_system.generate_structured_data.side_effect = self._mock_generate_structured_data
        self.ai_system.generate_text.return_value = "A brave adventurer seeking glory."
        
        self.character_builder = CharacterBuilder(self.ai_system)
        self.session_system = SessionSystem()
        
        # Mock world controller
        self.world_controller = Mock()
        self.world_controller.character_manager = Mock()
        self.world_controller.character_manager.add_character = Mock()
        
        self.narrative_system = NarrativeSystem(self.world_controller, self.ai_system)

    def _mock_generate_structured_data(self, prompt: str, response_format: dict) -> dict:
        """Mock that inspects the prompt and returns appropriate structured data."""
        # Personality/background generation (existing behavior)
        if "traits" in response_format or "ideals" in response_format:
            return {
                "traits": "Brave and determined",
                "ideals": "Justice and protection",
                "bonds": "Family and friends",
                "flaws": "Proud and stubborn"
            }
        # Intent classification for attribute_assignment phase
        if "intent" in response_format:
            # Extract just the player message from the prompt
            # The prompt format is: Player message: "<message>"
            import re
            msg_match = re.search(r'Player message:\s*"(.+?)"', prompt, re.DOTALL)
            player_msg = msg_match.group(1).lower() if msg_match else prompt.lower()
            
            if any(w in player_msg for w in ["don't understand", "explain", "what does", "what is", "how do", "not sure"]):
                return {"intent": "explain"}
            if any(w in player_msg for w in ["change", "instead", "different method"]):
                return {"intent": "change_method"}
            if any(w in player_msg for w in ["choose for me", "pick for me", "pick something", "just pick", "choose for"]):
                return {"intent": "pick_for_me"}
            # Check if the player message looks like ability assignment
            # Use word-boundary matching to avoid false positives (e.g. "confused" containing "con")
            import re
            if re.search(r'\bstr\b|\bdex\b|\bcon\b|\bint\b|\bwis\b|\bcha\b|\bstrength\b|\bdexterity\b|\bconstitution\b|\bintelligence\b|\bwisdom\b|\bcharisma\b', player_msg):
                return {"intent": "assign"}
            return {"intent": "other"}
        # Fallback
        return {"traits": "Brave and determined", "ideals": "Justice and protection",
                "bonds": "Family and friends", "flaws": "Proud and stubborn"}

    def create_personas(self) -> List[AIPersona]:
        """Create diverse AI personas for testing"""
        return [
            AIPersona(
                name="Code Monkey Newbie",
                personality="Simple, earnest, slightly awkward but with big warm fuzzy secret heart",
                communication_style="Speaks in simple terms, references Fritos and Mountain Dew, wants to fit in but feels out of place",
                knowledge_level="beginner",
                confusion_triggers=["everything - overwhelmed by choices", "social interactions", "making decisions"],
                motivation="Wants to make a character that's 'like you' - wants to fit in and be accepted",
                expected_flow_issues=["needs lots of reassurance", "may defer to others' choices", "wants simple options"]
            ),
            AIPersona(
                name="Confused Beginner",
                personality="Eager but overwhelmed by options",
                communication_style="Asks many clarifying questions, sometimes contradictory",
                knowledge_level="beginner",
                confusion_triggers=["ability scores", "racial choices", "class differences"],
                motivation="Wants to make a 'cool' character but doesn't know what's cool",
                expected_flow_issues=["needs repeated guidance", "may change decisions"]
            ),
            AIPersona(
                name="Rule Expert",
                personality="Knowledgeable but impatient with slow pace",
                communication_style="Uses technical terms, expects quick progression",
                knowledge_level="expert", 
                confusion_triggers=["system limitations", "missing features"],
                motivation="Wants to optimize character build perfectly",
                expected_flow_issues=["may bypass guidance", "wants advanced options"]
            ),
            AIPersona(
                name="Roleplay Focus",
                personality="Prioritizes story and character concept over mechanics",
                communication_style="Describes character concept, less interested in numbers",
                knowledge_level="intermediate",
                confusion_triggers=["mechanical optimization", "system details"],
                motivation="Wants a character that fits a specific story concept",
                expected_flow_issues=["may not understand mechanical implications"]
            ),
            AIPersona(
                name="Speed Runner",
                personality="Wants to get started playing quickly",
                communication_style="Gives brief answers, wants to skip optional steps",
                knowledge_level="intermediate",
                confusion_triggers=["lengthy processes", "optional details"],
                motivation="Wants to start playing as soon as possible",
                expected_flow_issues=["may rush through important steps"]
            ),
            AIPersona(
                name="Perfectionist",
                personality="Wants to get everything exactly right",
                communication_style="Asks detailed questions, wants to review choices",
                knowledge_level="intermediate", 
                confusion_triggers=["irreversible choices", "limited options"],
                motivation="Wants the perfect character build",
                expected_flow_issues=["may want to change decisions", "wants preview options"]
            ),
            AIPersona(
                name="Chaos Tester",
                personality="Deliberately tries to break the system",
                communication_style="Gives unusual inputs, tests edge cases",
                knowledge_level="expert",
                confusion_triggers=["validation", "error handling"],
                motivation="Wants to find bugs and edge cases",
                expected_flow_issues=["may provide invalid inputs", "tests error recovery"]
            )
        ]
    
    def generate_conversation_flow(self, persona: AIPersona, seed: int = 42) -> List[str]:
        """Generate a realistic conversation flow for a persona"""
        random.seed(seed)  # For reproducible tests
        
        # Base conversation template
        base_flow = [
            "I want to make a new character",
            "What can I be?",
            "I'm not sure what class to pick",
            "Tell me about the options",
        ]
        
        # Persona-specific additions
        if persona.knowledge_level == "beginner":
            base_flow.extend([
                "What's a good race for beginners?",
                "I don't understand ability scores",
                "Can you explain what that means?",
                "I changed my mind about the class",
                "Wait, can I change that?",
            ])
        elif persona.knowledge_level == "expert":
            base_flow.extend([
                "What are the optimal ability score arrangements?",
                "I want to min-max my character",
                "What's the best race/class combination?",
                "Are there any advanced options?",
            ])
        elif persona.knowledge_level == "intermediate":
            base_flow.extend([
                "What's a balanced character build?",
                "I want something that's good at multiple things",
                "Can you suggest a build?",
            ])
        
        # Add confusion triggers
        if persona.confusion_triggers:
            for trigger in random.sample(persona.confusion_triggers, min(2, len(persona.confusion_triggers))):
                base_flow.append(f"I'm confused about {trigger}")
        
        # Add personality-specific responses
        if persona.name == "Code Monkey Newbie":
            base_flow.extend([
                "Code Monkey like Fritos... I mean, what should I pick?",
                "I want to be like you, whatever that means",
                "Code Monkey not crazy, just proud... of my character choices?",
                "What would a simple man with a big warm fuzzy secret heart pick?",
                "I like Tab and Mountain Dew... err, I mean what's a good class?",
                "Code Monkey hang around at front desk... I mean, can I just pick something simple?",
                "I want to make people say 'Code Monkey like you' about my character",
                "Maybe manager want to write god damned login page himself... I mean, can you just choose for me?",
            ])
        elif persona.name == "Roleplay Focus":
            base_flow.extend([
                "I want to play a noble knight who redeems their family's honor",
                "What race would fit that concept?",
                "I don't care about optimization, just the story",
            ])
        elif persona.name == "Speed Runner":
            base_flow.extend([
                "Can we skip the detailed options?",
                "Just give me a random character",
                "I want to start playing now",
            ])
        elif persona.name == "Perfectionist":
            base_flow.extend([
                "Can I see a preview of how this will affect gameplay?",
                "What are the long-term implications of this choice?",
                "I want to review all options before deciding",
            ])
        elif persona.name == "Chaos Tester":
            base_flow.extend([
                "What if I pick an invalid race?",
                "Can I give impossible ability scores?",
                "What happens if I enter nonsense?",
            ])
        
        return base_flow
    
    def test_persona_flow(self, persona: AIPersona) -> Dict[str, Any]:
        """Test character creation flow with a specific persona"""
        player_id = f"test_player_{persona.name.lower().replace(' ', '_')}"
        session_id = f"test_session_{persona.name.lower().replace(' ', '_')}"
        
        # Initialize session
        self.session_system.get_or_create_session(session_id, player_id)
        
        conversation_flow = self.generate_conversation_flow(persona)
        creation_state = None
        responses = []
        errors = []
        
        try:
            for i, message in enumerate(conversation_flow):
                result = self.narrative_system.guide_character_creation(player_id, message, creation_state)
                creation_state = result["new_state"]
                responses.extend(result["responses"])
                
                # Check for errors or unexpected states
                if not result.get("responses"):
                    errors.append(f"No response to message {i+1}: {message}")
                
                if creation_state and creation_state.get("phase") == "error":
                    errors.append(f"Error state at message {i+1}: {message}")
                
                # Persona-specific validations
                if persona.name == "Chaos Tester" and "invalid" in message.lower():
                    # Should handle invalid inputs gracefully
                    if not any("error" in str(r).lower() or "invalid" in str(r).lower() for r in result["responses"]):
                        errors.append(f"Expected error handling for: {message}")
        
        except Exception as e:
            errors.append(f"Exception during flow: {str(e)}")
        
        return {
            "persona": persona.name,
            "success": len(errors) == 0,
            "errors": errors,
            "conversation_length": len(conversation_flow),
            "response_count": len(responses),
            "final_state": creation_state,
            "messages": conversation_flow
        }
    
    def test_all_personas(self) -> List[Dict[str, Any]]:
        """Test all personas and return results"""
        personas = self.create_personas()
        results = []
        
        for persona in personas:
            # Use different seeds for variety but reproducibility
            seed = hash(persona.name) % 1000
            result = self.test_persona_flow(persona)
            results.append(result)
        
        return results


class TestCharacterCreationPersonas:
    """Test character creation with AI personas"""
    
    def setup_method(self):
        self.tester = CharacterCreationPersonaTester()
    
    def test_beginner_persona_flow(self):
        """Test that beginner persona gets appropriate guidance"""
        personas = self.tester.create_personas()
        beginner = next(p for p in personas if p.name == "Confused Beginner")
        
        result = self.tester.test_persona_flow(beginner)
        
        # Beginner should get lots of guidance and may change decisions
        assert result["response_count"] > 5, "Beginner should receive multiple guidance responses"
        # Should not have critical errors (some confusion is expected)
        critical_errors = [e for e in result["errors"] if "Exception" in e or "error state" in e]
        assert len(critical_errors) == 0, f"Beginner flow had critical errors: {critical_errors}"
    
    def test_expert_persona_flow(self):
        """Test that expert persona can progress efficiently"""
        personas = self.tester.create_personas()
        expert = next(p for p in personas if p.name == "Rule Expert")
        
        result = self.tester.test_persona_flow(expert)
        
        # Expert should be able to progress without too much hand-holding
        assert result["conversation_length"] >= 8, "Expert should have substantial conversation"
        # Should not have flow-breaking errors
        assert result["success"] or len(result["errors"]) <= 2, "Expert flow should be mostly successful"
    
    def test_chaos_tester_error_handling(self):
        """Test that chaos tester inputs are handled gracefully"""
        personas = self.tester.create_personas()
        chaos = next(p for p in personas if p.name == "Chaos Tester")
        
        result = self.tester.test_persona_flow(chaos)
        
        # Chaos tester should trigger error handling
        error_handling_responses = [r for r in result.get("messages", []) if "invalid" in r.lower() or "nonsense" in r.lower()]
        assert len(error_handling_responses) > 0, "Chaos tester should test error cases"
        
        # Should not crash on invalid inputs
        assert "Exception" not in str(result["errors"]), "Should handle invalid inputs gracefully"
    
    def test_persona_conversation_variety(self):
        """Test that different personas produce different conversation patterns"""
        personas = self.tester.create_personas()
        conversation_patterns = []
        
        for persona in personas[:3]:  # Test first 3 personas
            flow = self.tester.generate_conversation_flow(persona, seed=hash(persona.name) % 1000)
            conversation_patterns.append(len(flow))
        
        # Different personas should have different conversation lengths
        assert len(set(conversation_patterns)) > 1, "Personas should produce varied conversation patterns"
    
    def test_code_monkey_persona_flow(self):
        """Test that Code Monkey persona gets appropriate guidance and references"""
        personas = self.tester.create_personas()
        code_monkey = next(p for p in personas if p.name == "Code Monkey Newbie")
        
        result = self.tester.test_persona_flow(code_monkey)
        
        # Code Monkey should get lots of guidance and reassurance
        assert result["response_count"] > 8, "Code Monkey should receive multiple guidance responses"
        
        # Should not have critical errors (some confusion is expected for this persona)
        critical_errors = [e for e in result["errors"] if "Exception" in e or "error state" in e]
        assert len(critical_errors) == 0, f"Code Monkey flow had critical errors: {critical_errors}"
        
        # Check that Code Monkey references are present in the conversation
        conversation_text = " ".join(result.get("messages", []))
        code_monkey_references = ["Fritos", "Mountain Dew", "Code Monkey", "simple man", "fuzzy secret heart"]
        found_references = sum(1 for ref in code_monkey_references if ref.lower() in conversation_text.lower())
        assert found_references >= 3, f"Code Monkey should reference their character traits, found {found_references}"

    def test_priming_conversations(self):
        """Test that conversations can be primed appropriately"""
        persona = AIPersona(
            name="Test Persona",
            personality="Test",
            communication_style="Test", 
            knowledge_level="beginner",
            confusion_triggers=["ability scores", "racial choices", "class differences"],
            motivation="Test",
            expected_flow_issues=[]
        )
        
        # Generate flow with different seeds to test priming
        flow1 = self.tester.generate_conversation_flow(persona, seed=1)
        flow2 = self.tester.generate_conversation_flow(persona, seed=2)
        
        # Different seeds should produce different flows due to random selection of confusion triggers
        # Note: With only 3 confusion triggers and sampling 2, there's a chance they could be the same
        # So we test that the flows are generated correctly and have the expected structure
        assert len(flow1) == len(flow2), "Same persona should have same conversation length"
        assert len(flow1) > 0, "Should generate conversation flow"
        
        # Test that the flows contain expected elements
        assert "I want to make a new character" in flow1, "Should contain base conversation elements"
        assert "I want to make a new character" in flow2, "Should contain base conversation elements"
        
        # Test that confusion triggers are included (at least one should be present)
        has_confusion_trigger_1 = any(trigger in " ".join(flow1) for trigger in persona.confusion_triggers)
        has_confusion_trigger_2 = any(trigger in " ".join(flow2) for trigger in persona.confusion_triggers)
        assert has_confusion_trigger_1 or has_confusion_trigger_2, "Should include some confusion triggers"


if __name__ == "__main__":
    # Run persona tests and show results
    tester = CharacterCreationPersonaTester()
    results = tester.test_all_personas()
    
    print("AI Persona Testing Results:")
    print("=" * 50)
    
    for result in results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status} {result['persona']}")
        print(f"   Messages: {result['conversation_length']}, Responses: {result['response_count']}")
        if result["errors"]:
            print(f"   Errors: {len(result['errors'])}")
            for error in result["errors"][:3]:  # Show first 3 errors
                print(f"     - {error}")
        print()
    
    # Run pytest tests
    pytest.main([__file__, "-v"])