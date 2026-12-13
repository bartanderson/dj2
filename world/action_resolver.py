"""
Action Resolution System - Handles skill checks, saves, and contested checks.

This module implements:
- Skill checks (ability + proficiency vs DC)
- Saving throws (ability + proficiency vs DC)
- Contested checks (opposed rolls)
- Integration with oracle system for graded outcomes
- Event emission for escalation

Integration points:
- Uses dnd_data for character stats and skills
- Integrates with AuthoritySystem for validation
- Works with oracle system for outcome degrees
- Emits events via EventLog
"""

import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
from world.character import Character, ability_modifier, proficiency_bonus_for_level
from world.event_log import get_event_log


class CheckType(Enum):
    """Types of checks that can be made"""
    SKILL_CHECK = "skill_check"
    SAVING_THROW = "saving_throw"
    CONTESTED_CHECK = "contested_check"
    ABILITY_CHECK = "ability_check"


class CheckOutcome(Enum):
    """Possible outcomes of a check"""
    CRITICAL_SUCCESS = "critical_success"  # Natural 20 or success by 5+
    SUCCESS = "success"                     # Success by 1-4
    FAILURE = "failure"                     # Failure by 1-4
    CRITICAL_FAILURE = "critical_failure"   # Natural 1 or failure by 5+


@dataclass
class CheckResult:
    """Result of a skill check or save"""
    check_type: CheckType
    ability_score: int
    ability_modifier: int
    proficiency_bonus: int
    roll: int
    total: int
    dc: int
    success: bool
    margin: int  # total - dc (positive = success, negative = failure)
    outcome: CheckOutcome
    is_natural_20: bool = False
    is_natural_1: bool = False
    oracle_result: Optional[Dict[str, Any]] = None


class ActionResolver:
    """Resolves skill checks, saving throws, and contested checks"""
    
    def __init__(self):
        self.event_log = get_event_log()
        # Oracle system integration will be added when oracle_system.py is created
        self.oracle_system = None
    
    def resolve_skill_check(
        self,
        character: Character,
        skill_name: str,
        dc: int,
        advantage: bool = False,
        disadvantage: bool = False,
        context: Optional[Dict[str, Any]] = None
    ) -> CheckResult:
        """
        Resolve a skill check.
        
        Args:
            character: The character making the check
            skill_name: Name of the skill (e.g., "Athletics", "Perception")
            dc: Difficulty class (target number)
            advantage: Roll with advantage (take higher of 2d20)
            disadvantage: Roll with disadvantage (take lower of 2d20)
            context: Optional context for oracle lookup
            
        Returns:
            CheckResult with roll, success, and outcome
        """
        # Determine ability score for the skill
        ability_score = self._get_skill_ability_score(character, skill_name)
        ability_mod = ability_modifier(ability_score)
        
        # Determine proficiency bonus
        proficiency_bonus = 0
        if self._character_has_proficiency(character, skill_name):
            proficiency_bonus = proficiency_bonus_for_level(character.level)
        
        # Roll the check
        roll_result = self._roll_check(ability_mod, proficiency_bonus, advantage, disadvantage)
        roll = roll_result["roll"]
        total = roll_result["total"]
        
        # Determine success
        success = total >= dc
        margin = total - dc
        
        # Determine outcome degree
        outcome = self._determine_outcome(roll, margin)
        
        # Create result
        result = CheckResult(
            check_type=CheckType.SKILL_CHECK,
            ability_score=ability_score,
            ability_modifier=ability_mod,
            proficiency_bonus=proficiency_bonus,
            roll=roll,
            total=total,
            dc=dc,
            success=success,
            margin=margin,
            outcome=outcome,
            is_natural_20=(roll == 20),
            is_natural_1=(roll == 1)
        )
        
        # Get oracle result if available (oracle system integration pending)
        # if context and self.oracle_system:
        #     oracle_table = self._get_oracle_table_for_skill(skill_name)
        #     if oracle_table:
        #         oracle_result = self.oracle_system.roll_for_degree(
        #             oracle_table,
        #             outcome,
        #             die_sides=12
        #         )
        #         result.oracle_result = {
        #             "table": oracle_table,
        #             "effect": oracle_result.effect,
        #             "roll_range": oracle_result.roll_range
        #         }
        
        # Emit event
        self.event_log.emit(
            "action.skill_check.resolved",
            {
                "session_id": context.get("session_id", "unknown") if context else "unknown",
                "character_id": character.id,
                "character_name": character.name,
                "skill": skill_name,
                "dc": dc,
                "roll": roll,
                "total": total,
                "success": success,
                "margin": margin,
                "outcome": outcome.value,
                "advantage": advantage,
                "disadvantage": disadvantage,
                "oracle_result": result.oracle_result
            },
            source_system="action_resolver",
            actor_id=character.id
        )
        
        return result
    
    def resolve_saving_throw(
        self,
        character: Character,
        ability_name: str,
        dc: int,
        advantage: bool = False,
        disadvantage: bool = False,
        context: Optional[Dict[str, Any]] = None
    ) -> CheckResult:
        """
        Resolve a saving throw.
        
        Args:
            character: The character making the save
            ability_name: Name of the ability (STR, DEX, CON, INT, WIS, CHA)
            dc: Difficulty class
            advantage: Roll with advantage
            disadvantage: Roll with disadvantage
            context: Optional context for oracle lookup
            
        Returns:
            CheckResult with roll, success, and outcome
        """
        ability_score = character.abilities.get(ability_name, 10)
        ability_mod = ability_modifier(ability_score)
        
        # Determine proficiency bonus
        proficiency_bonus = 0
        if self._character_has_save_proficiency(character, ability_name):
            proficiency_bonus = proficiency_bonus_for_level(character.level)
        
        # Roll the check
        roll_result = self._roll_check(ability_mod, proficiency_bonus, advantage, disadvantage)
        roll = roll_result["roll"]
        total = roll_result["total"]
        
        # Determine success
        success = total >= dc
        margin = total - dc
        
        # Determine outcome degree
        outcome = self._determine_outcome(roll, margin)
        
        # Create result
        result = CheckResult(
            check_type=CheckType.SAVING_THROW,
            ability_score=ability_score,
            ability_modifier=ability_mod,
            proficiency_bonus=proficiency_bonus,
            roll=roll,
            total=total,
            dc=dc,
            success=success,
            margin=margin,
            outcome=outcome,
            is_natural_20=(roll == 20),
            is_natural_1=(roll == 1)
        )
        
        # Emit event
        self.event_log.emit(
            "action.saving_throw.resolved",
            {
                "session_id": context.get("session_id", "unknown") if context else "unknown",
                "character_id": character.id,
                "character_name": character.name,
                "ability": ability_name,
                "dc": dc,
                "roll": roll,
                "total": total,
                "success": success,
                "margin": margin,
                "outcome": outcome.value,
                "advantage": advantage,
                "disadvantage": disadvantage
            },
            source_system="action_resolver",
            actor_id=character.id
        )
        
        return result
    
    def resolve_contested_check(
        self,
        character1: Character,
        character2: Character,
        skill_name: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Resolve a contested check between two characters.
        
        Both characters roll the same skill check, higher total wins.
        Ties go to the higher ability score.
        
        Args:
            character1: First character
            character2: Second character
            skill_name: Name of the skill being contested
            context: Optional context for oracle lookup
            
        Returns:
            Dict with results for both characters and winner
        """
        # Resolve both checks
        result1 = self.resolve_skill_check(character1, skill_name, dc=0)  # DC=0 for contested
        result2 = self.resolve_skill_check(character2, skill_name, dc=0)
        
        # Determine winner
        if result1.total > result2.total:
            winner = character1
            winner_result = result1
            loser = character2
            loser_result = result2
        elif result2.total > result1.total:
            winner = character2
            winner_result = result2
            loser = character1
            loser_result = result1
        else:
            # Tie: compare ability scores
            ability1 = self._get_skill_ability_score(character1, skill_name)
            ability2 = self._get_skill_ability_score(character2, skill_name)
            
            if ability1 > ability2:
                winner = character1
                winner_result = result1
                loser = character2
                loser_result = result2
            elif ability2 > ability1:
                winner = character2
                winner_result = result2
                loser = character1
                loser_result = result1
            else:
                # Still tied: re-roll (simplified: character1 wins)
                winner = character1
                winner_result = result1
                loser = character2
                loser_result = result2
        
        # Emit event
        self.event_log.emit(
            "action.contested_check.resolved",
            {
                "session_id": context.get("session_id", "unknown") if context else "unknown",
                "character1_id": character1.id,
                "character1_name": character1.name,
                "character1_total": result1.total,
                "character2_id": character2.id,
                "character2_name": character2.name,
                "character2_total": result2.total,
                "winner_id": winner.id,
                "winner_name": winner.name,
                "skill": skill_name
            },
            source_system="action_resolver",
            actor_id=winner.id
        )
        
        return {
            "character1_result": result1,
            "character2_result": result2,
            "winner": winner,
            "winner_result": winner_result,
            "loser": loser,
            "loser_result": loser_result
        }
    
    def resolve_ability_check(
        self,
        character: Character,
        ability_name: str,
        dc: int,
        advantage: bool = False,
        disadvantage: bool = False
    ) -> CheckResult:
        """
        Resolve a raw ability check (no skill proficiency).
        
        Args:
            character: The character making the check
            ability_name: Name of the ability (STR, DEX, CON, INT, WIS, CHA)
            dc: Difficulty class
            advantage: Roll with advantage
            disadvantage: Roll with disadvantage
            
        Returns:
            CheckResult with roll, success, and outcome
        """
        ability_score = character.abilities.get(ability_name, 10)
        ability_mod = ability_modifier(ability_score)
        
        # Roll the check (no proficiency bonus for raw ability checks)
        roll_result = self._roll_check(ability_mod, 0, advantage, disadvantage)
        roll = roll_result["roll"]
        total = roll_result["total"]
        
        # Determine success
        success = total >= dc
        margin = total - dc
        
        # Determine outcome degree
        outcome = self._determine_outcome(roll, margin)
        
        # Create result
        result = CheckResult(
            check_type=CheckType.ABILITY_CHECK,
            ability_score=ability_score,
            ability_modifier=ability_mod,
            proficiency_bonus=0,
            roll=roll,
            total=total,
            dc=dc,
            success=success,
            margin=margin,
            outcome=outcome,
            is_natural_20=(roll == 20),
            is_natural_1=(roll == 1)
        )
        
        # Emit event
        self.event_log.emit(
            "action.ability_check.resolved",
            {
                "session_id": "unknown",  # Ability checks don't have context parameter
                "character_id": character.id,
                "character_name": character.name,
                "ability": ability_name,
                "dc": dc,
                "roll": roll,
                "total": total,
                "success": success,
                "margin": margin,
                "outcome": outcome.value,
                "advantage": advantage,
                "disadvantage": disadvantage
            },
            source_system="action_resolver",
            actor_id=character.id
        )
        
        return result
    
    # Helper methods
    
    def _roll_check(
        self,
        ability_mod: int,
        proficiency_bonus: int,
        advantage: bool = False,
        disadvantage: bool = False
    ) -> Dict[str, Any]:
        """Roll a d20 check with modifiers"""
        if advantage and not disadvantage:
            # Roll 2d20, take higher
            roll1 = random.randint(1, 20)
            roll2 = random.randint(1, 20)
            roll = max(roll1, roll2)
        elif disadvantage and not advantage:
            # Roll 2d20, take lower
            roll1 = random.randint(1, 20)
            roll2 = random.randint(1, 20)
            roll = min(roll1, roll2)
        else:
            # Normal roll
            roll = random.randint(1, 20)
        
        total = roll + ability_mod + proficiency_bonus
        
        return {
            "roll": roll,
            "total": total,
            "ability_mod": ability_mod,
            "proficiency_bonus": proficiency_bonus
        }
    
    def _determine_outcome(self, roll: int, margin: int) -> CheckOutcome:
        """Determine the outcome degree based on roll and margin"""
        # Natural 20 is always critical success
        if roll == 20:
            return CheckOutcome.CRITICAL_SUCCESS
        
        # Natural 1 is always critical failure
        if roll == 1:
            return CheckOutcome.CRITICAL_FAILURE
        
        # Success by 5+ is critical success
        if margin >= 5:
            return CheckOutcome.CRITICAL_SUCCESS
        
        # Success by 1-4 is success
        if margin >= 1:
            return CheckOutcome.SUCCESS
        
        # Failure by 1-4 is failure
        if margin >= -4:
            return CheckOutcome.FAILURE
        
        # Failure by 5+ is critical failure
        return CheckOutcome.CRITICAL_FAILURE
    
    def _get_skill_ability_score(self, character: Character, skill_name: str) -> int:
        """Get the ability score for a skill"""
        # Map skill names to ability scores (simplified mapping)
        skill_to_ability = {
            "acrobatics": "DEX",
            "animal_handling": "WIS",
            "arcana": "INT",
            "athletics": "STR",
            "deception": "CHA",
            "history": "INT",
            "insight": "WIS",
            "intimidation": "CHA",
            "investigation": "INT",
            "medicine": "WIS",
            "nature": "INT",
            "perception": "WIS",
            "performance": "CHA",
            "persuasion": "CHA",
            "religion": "INT",
            "sleight_of_hand": "DEX",
            "stealth": "DEX",
            "survival": "WIS"
        }
        
        # Normalize skill name
        skill_lower = skill_name.lower().replace(" ", "_")
        ability_name = skill_to_ability.get(skill_lower, "STR")
        
        return character.abilities.get(ability_name, 10)
    
    def _character_has_proficiency(self, character: Character, skill_name: str) -> bool:
        """Check if character has proficiency in a skill"""
        skill_lower = skill_name.lower()
        return any(skill_lower in prof.lower() for prof in character.skill_proficiencies)
    
    def _character_has_save_proficiency(self, character: Character, ability_name: str) -> bool:
        """Check if character has proficiency in a saving throw"""
        ability_lower = ability_name.lower()
        return any(ability_lower in save.lower() for save in character.save_proficiencies)
    
    def _get_oracle_table_for_skill(self, skill_name: str) -> Optional[str]:
        """Get the oracle table name for a skill, if one exists"""
        # Map skills to oracle tables
        skill_to_table = {
            "persuasion": "social_outcomes",
            "intimidation": "social_outcomes",
            "deception": "social_outcomes",
            "perception": "exploration_outcomes",
            "investigation": "exploration_outcomes",
            "survival": "exploration_outcomes"
        }
        
        skill_lower = skill_name.lower()
        return skill_to_table.get(skill_lower)


# Singleton access
_action_resolver_instance = None

def get_action_resolver() -> ActionResolver:
    """Get or create the global ActionResolver instance"""
    global _action_resolver_instance
    if _action_resolver_instance is None:
        _action_resolver_instance = ActionResolver()
    return _action_resolver_instance