#!/usr/bin/env python
"""
Demonstrate the Code Monkey persona conversation without full imports
"""

def show_code_monkey_demo():
    print("🐵 CODE MONKEY PERSONA DEMONSTRATION 🐵")
    print("=" * 60)
    print()
    
    print("PERSONA CHARACTERIZATION:")
    print("-" * 30)
    print("Name: Code Monkey Newbie")
    print("Personality: Simple, earnest, slightly awkward but with big warm fuzzy secret heart")
    print("Communication Style: Speaks in simple terms, references Fritos and Mountain Dew,")
    print("                   wants to fit in but feels out of place")
    print("Knowledge Level: beginner")
    print("Motivation: Wants to make a character that's 'like you' - wants to fit in and be accepted")
    print("Confusion Triggers: everything - overwhelmed by choices, social interactions, making decisions")
    print("Expected Flow Issues: needs lots of reassurance, may defer to others' choices, wants simple options")
    print()
    
    print("CONVERSATION FLOW:")
    print("-" * 30)
    conversation = [
        "I want to make a new character",
        "What can I be?",
        "I'm not sure what class to pick", 
        "Tell me about the options",
        "What's a good race for beginners?",
        "I don't understand ability scores",
        "Can you explain what that means?",
        "I changed my mind about the class",
        "Wait, can I change that?",
        "I'm confused about ability scores",
        "I'm confused about racial choices", 
        "I'm confused about class differences",
        "Code Monkey like Fritos... I mean, what should I pick?",
        "I want to be like you, whatever that means",
        "Code Monkey not crazy, just proud... of my character choices?",
        "What would a simple man with a big warm fuzzy secret heart pick?",
        "I like Tab and Mountain Dew... err, I mean what's a good class?",
        "Code Monkey hang around at front desk... I mean, can I just pick something simple?",
        "I want to make people say 'Code Monkey like you' about my character",
        "Maybe manager want to write god damned login page himself... I mean, can you just choose for me?"
    ]
    
    for i, line in enumerate(conversation, 1):
        print(f"{i:2d}. {line}")
    
    print()
    print("CODE MONKEY THEMES IN CONVERSATION:")
    print("-" * 30)
    themes = {
        "Fritos": "Simple likes (from song)",
        "Mountain Dew": "Simple likes (from song)", 
        "Code Monkey": "Self-reference (from song)",
        "simple man": "Self-description (from song)",
        "fuzzy secret heart": "Hidden depths (from song)",
        "like you": "Desire to fit in (from song)",
        "not crazy, just proud": "Self-acceptance (from song)",
        "manager": "Authority references (from song)",
        "login page": "Work references (from song)"
    }
    
    conversation_text = " ".join(conversation).lower()
    for theme, description in themes.items():
        status = "✅" if theme.lower() in conversation_text else "❌"
        print(f"{status} '{theme}' ({description})")
    
    print()
    print("WHAT THIS TESTS:")
    print("-" * 30)
    print("• How the system handles a brand new RPG player with pop culture references")
    print("• Whether the guidance is appropriate for someone overwhelmed by choices")
    print("• If the system can handle non-standard input patterns")
    print("• Whether reassurance and simple options are provided")
    print("• If the character creation flow works for someone who wants to 'fit in'")
    print()
    print("This persona represents a real type of new player: someone excited but")
    print("overwhelmed, who might reference pop culture, and needs extra guidance")
    print("and reassurance to make character creation choices.")

if __name__ == "__main__":
    show_code_monkey_demo()