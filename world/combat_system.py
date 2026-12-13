"""
Combat System - Turn-based combat with OG System rules.

This module implements the core combat mechanics:
- Initiative rolls and turn order
- Attack resolution (d20 + modifier vs defense)
- Damage calculation and HP tracking
- Victory/defeat conditions
- Flee mechanics
- Event emission for escalation

Integration points:
- Uses dnd_data for character/monster stats
- Emits events via EventLog
- Integrates with FSM via generic_fsm
- Works with oracle system for outcome degrees
"""

import random
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from world.character import Character, ability_modifier, proficiency_bonus_for_level
from world.bestiary import Monster
from world.event_log import get_event_log
from world.encounter_models import MonsterInstance


class CombatOutcome(Enum):
    """Possible combat outcomes"""
    VICTORY = "victory"
    DEFEAT = "defeat"
    FLED = "fled"


@dataclass
class CombatParticipant:
    """Represents a combatant (player or enemy)"""
    id: str
    name: str
    hp: int
    max_hp: int
    defense: int
    attack_bonus: int
    damage_dice: str
    damage_bonus: int
    is_player: bool = False
    conditions: List[str] = field(default_factory=list)
    
    def is_alive(self) -> bool:
        return self.hp > 0
    
    def take_damage(self, damage: int) -> bool:
        """Apply damage, return True if this kills the participant"""
        self.hp = max(0, self.hp - damage)
        return self.hp == 0
    
    def heal(self, amount: int):
        """Heal the participant"""
        self.hp = min(self.max_hp, self.hp + amount)


@dataclass
class CombatState:
    """State of an active combat encounter"""
    session_id: str
    player: CombatParticipant
    enemy: CombatParticipant
    round_number: int = 1
    player_defense_mod: int = 0  # temporary defense from defend action
    combat_log: List[Dict[str, Any]] = field(default_factory=list)
    outcome: Optional[CombatOutcome] = None


class DiceRoller:
    """Simple dice roller for combat"""
    
    @staticmethod
    def roll(dice_string: str) -> Dict[str, Any]:
        """
        Roll dice with format like "1d8+3" or "d20"
        
        Returns:
            Dict with 'rolls', 'total', 'modifier'
        """
        import re
        
        match = re.match(r'(\d*)d(\d+)([+-]\d+)?', dice_string)
        if not match:
            return {"error": f"Cannot parse dice: {dice_string}", "rolls": [], "total": 0}
        
        num_dice_str, die_sides_str, modifier_str = match.groups()
        num_dice = int(num_dice_str) if num_dice_str else 1
        die_sides = int(die_sides_str)
        modifier = int(modifier_str) if modifier_str else 0
        
        rolls = [random.randint(1, die_sides) for _ in range(num_dice)]
        total = sum(rolls) + modifier
        
        return {
            "rolls": rolls,
            "total": total,
            "modifier": modifier,
            "dice_string": dice_string
        }
    
    @staticmethod
    def roll_initiative(dexterity_mod: int) -> Dict[str, Any]:
        """Roll initiative: d20 + dexterity modifier"""
        d20_roll = random.randint(1, 20)
        total = d20_roll + dexterity_mod
        return {
            "rolls": [d20_roll],
            "total": total,
            "modifier": dexterity_mod
        }


class CombatSystem:
    """Core combat system for turn-based encounters"""
    
    def __init__(self):
        self.event_log = get_event_log()
        self.dice_roller = DiceRoller()
        self.active_combats: Dict[str, CombatState] = {}
    
    def create_participant_from_character(self, character: Character) -> CombatParticipant:
        """Create a combat participant from a Character object"""
        str_mod = ability_modifier(character.abilities.get("STR", 10))
        dex_mod = ability_modifier(character.abilities.get("DEX", 10))
        
        # Use equipped weapon if available, else unarmed
        weapon_damage = "1d4"  # default unarmed
        weapon_bonus = 0
        
        if character.weapons:
            # Use first equipped weapon (simplified)
            weapon = character.weapons[0]
            weapon_damage = "1d8"  # default longsword for now
            weapon_bonus = str_mod
        
        return CombatParticipant(
            id=character.id,
            name=character.name,
            hp=character.hp,
            max_hp=character.max_hp,
            defense=character.defense,
            attack_bonus=proficiency_bonus_for_level(character.level) + str_mod,
            damage_dice=weapon_damage,
            damage_bonus=weapon_bonus,
            is_player=True
        )
    
    def create_participant_from_monster(self, monster_instance: MonsterInstance) -> CombatParticipant:
        """Create a combat participant from a MonsterInstance"""
        monster = Monster.get(monster_instance.monster_id)
        if not monster:
            raise ValueError(f"Monster not found: {monster_instance.monster_id}")
        
        dex_mod = ability_modifier(monster.attributes.get("DEX", 10))
        
        return CombatParticipant(
            id=monster_instance.monster_id,
            name=monster.name,
            hp=monster_instance.current_hp,
            max_hp=monster.hp,
            defense=monster.defense,
            attack_bonus=dex_mod + monster.cr,  # simplified: use CR as attack bonus
            damage_dice=monster.damage,
            damage_bonus=0,
            is_player=False
        )
    
    def start_combat(self, session_id: str, player_character: Character, 
                     enemy_monster: MonsterInstance) -> Dict[str, Any]:
        """
        Start a combat encounter.
        
        Rolls initiative, creates combat state, emits combat.initiation.triggered.
        
        Args:
            session_id: Session identifier
            player_character: The player Character object
            enemy_monster: The enemy MonsterInstance
            
        Returns:
            Dict with combat state and initiative results
        """
        # Create participants
        player = self.create_participant_from_character(player_character)
        enemy = self.create_participant_from_monster(enemy_monster)
        
        # Roll initiative
        player_dex = ability_modifier(player_character.abilities.get("DEX", 10))
        enemy_dex = ability_modifier(Monster.get(enemy_monster.monster_id).attributes.get("DEX", 10))
        
        player_init = self.dice_roller.roll_initiative(player_dex)
        enemy_init = self.dice_roller.roll_initiative(enemy_dex)
        
        # Determine who goes first
        player_first = player_init["total"] >= enemy_init["total"]
        
        # Create combat state
        combat_state = CombatState(
            session_id=session_id,
            player=player,
            enemy=enemy
        )
        
        self.active_combats[session_id] = combat_state
        
        # Emit event
        self.event_log.emit(
            "combat.initiation.triggered",
            {
                "session_id": session_id,
                "player_id": player.id,
                "enemy_id": enemy.id,
                "player_initiative": player_init["total"],
                "enemy_initiative": enemy_init["total"],
                "player_first": player_first
            },
            source_system="combat",
            actor_id=player.id
        )
        
        return {
            "success": True,
            "combat_state": combat_state,
            "player_initiative": player_init["total"],
            "enemy_initiative": enemy_init["total"],
            "player_first": player_first,
            "message": f"Combat begins! {player.name} vs {enemy.name}"
        }
    
    def resolve_attack(self, session_id: str, attacker: CombatParticipant,
                       target: CombatParticipant) -> Dict[str, Any]:
        """
        Resolve an attack between attacker and target.
        
        Rolls d20 + attack bonus vs target defense. If hit, calculates damage.
        
        Args:
            session_id: Session identifier
            attacker: The attacking participant
            target: The target participant
            
        Returns:
            Dict with attack results (hit, damage, target_hp)
        """
        # Roll attack: d20 + attack bonus vs target defense
        d20_roll = random.randint(1, 20)
        attack_total = d20_roll + attacker.attack_bonus
        
        # Check for critical hit/fumble
        critical_hit = d20_roll == 20
        critical_fumble = d20_roll == 1
        
        hit = attack_total >= target.defense and not critical_fumble
        
        result = {
            "attacker_id": attacker.id,
            "attacker_name": attacker.name,
            "target_id": target.id,
            "target_name": target.name,
            "d20_roll": d20_roll,
            "attack_bonus": attacker.attack_bonus,
            "attack_total": attack_total,
            "target_defense": target.defense,
            "hit": hit,
            "critical_hit": critical_hit,
            "critical_fumble": critical_fumble,
            "damage": 0,
            "target_hp": target.hp
        }
        
        if hit:
            # Calculate damage
            damage_roll = self.dice_roller.roll(attacker.damage_dice)
            total_damage = damage_roll["total"] + attacker.damage_bonus
            
            # Critical hit: max damage + roll again
            if critical_hit:
                extra_damage = self.dice_roller.roll(attacker.damage_dice)
                total_damage += extra_damage["total"]
                result["critical_hit_damage"] = extra_damage["total"]
            
            # Apply damage
            target.take_damage(total_damage)
            
            result["damage"] = total_damage
            result["target_hp"] = target.hp
            result["damage_rolls"] = damage_roll["rolls"]
            
            # Emit attack resolved event
            self.event_log.emit(
                "combat.attack.resolved",
                {
                    "session_id": session_id,
                    **result
                },
                source_system="combat",
                actor_id=attacker.id
            )
            
            # Check for death
            if not target.is_alive():
                self.event_log.emit(
                    "combat.entity.killed",
                    {
                        "session_id": session_id,
                        "killed_id": target.id,
                        "killed_name": target.name,
                        "killed_by": attacker.id,
                        "killed_by_name": attacker.name
                    },
                    source_system="combat",
                    actor_id=attacker.id
                )
        
        return result
    
    def resolve_player_attack(self, session_id: str) -> Dict[str, Any]:
        """Player attacks enemy"""
        combat = self.active_combats.get(session_id)
        if not combat:
            return {"success": False, "error": "Combat not found"}
        
        result = self.resolve_attack(session_id, combat.player, combat.enemy)
        result["success"] = True
        result["combat_ended"] = not combat.enemy.is_alive()
        
        # Add to combat log
        combat.combat_log.append({
            "round": combat.round_number,
            "action": "player_attack",
            "result": result
        })
        
        return result
    
    def resolve_enemy_attack(self, session_id: str) -> Dict[str, Any]:
        """Enemy attacks player"""
        combat = self.active_combats.get(session_id)
        if not combat:
            return {"success": False, "error": "Combat not found"}
        
        result = self.resolve_attack(session_id, combat.enemy, combat.player)
        result["success"] = True
        result["combat_ended"] = not combat.player.is_alive()
        
        # Add to combat log
        combat.combat_log.append({
            "round": combat.round_number,
            "action": "enemy_attack",
            "result": result
        })
        
        return result
    
    def check_victory(self, session_id: str) -> Dict[str, Any]:
        """
        Check if combat has ended (victory or defeat).
        
        Returns:
            Dict with combat outcome if ended, or None if ongoing
        """
        combat = self.active_combats.get(session_id)
        if not combat:
            return {"success": False, "error": "Combat not found"}
        
        if not combat.enemy.is_alive():
            combat.outcome = CombatOutcome.VICTORY
            self.emit_combat_ended(session_id, CombatOutcome.VICTORY)
            return {"success": True, "ended": True, "outcome": "victory"}
        
        if not combat.player.is_alive():
            combat.outcome = CombatOutcome.DEFEAT
            self.emit_combat_ended(session_id, CombatOutcome.DEFEAT)
            return {"success": True, "ended": True, "outcome": "defeat"}
        
        return {"success": True, "ended": False}
    
    def emit_combat_ended(self, session_id: str, outcome: CombatOutcome):
        """Emit combat.ended event"""
        combat = self.active_combats.get(session_id)
        if not combat:
            return
        
        self.event_log.emit(
            "combat.ended",
            {
                "session_id": session_id,
                "outcome": outcome.value,
                "rounds": combat.round_number,
                "player_hp": combat.player.hp,
                "enemy_hp": combat.enemy.hp
            },
            source_system="combat",
            actor_id=combat.player.id
        )
        
        # Clean up active combat
        del self.active_combats[session_id]
    
    def attempt_flee(self, session_id: str, character: Character,
                     enemy: CombatParticipant) -> Dict[str, Any]:
        """
        Attempt to flee from combat.
        
        DC check: d20 + Athletics (STR mod) vs DC 10 + enemy DEX mod
        
        Returns:
            Dict with success/failure and details
        """
        str_mod = ability_modifier(character.abilities.get("STR", 10))
        
        # Roll athletics check
        d20_roll = random.randint(1, 20)
        athletics_total = d20_roll + str_mod
        
        # DC = 10 + enemy DEX modifier
        enemy_dex = ability_modifier(Monster.get(enemy.id).attributes.get("DEX", 10))
        dc = 10 + enemy_dex
        
        success = athletics_total >= dc
        
        self.event_log.emit(
            "combat.flee.attempted",
            {
                "session_id": session_id,
                "character_id": character.id,
                "athletics_roll": d20_roll,
                "athletics_total": athletics_total,
                "dc": dc,
                "success": success
            },
            source_system="combat",
            actor_id=character.id
        )
        
        if success:
            self.emit_combat_ended(session_id, CombatOutcome.FLED)
        
        return {
            "success": success,
            "athletics_roll": d20_roll,
            "athletics_total": athletics_total,
            "dc": dc,
            "message": "You fled successfully!" if success else "You failed to escape!"
        }
    
    def apply_defend(self, session_id: str) -> Dict[str, Any]:
        """
        Apply defend action: +2 defense for enemy turn.
        
        Returns:
            Dict with updated defense
        """
        combat = self.active_combats.get(session_id)
        if not combat:
            return {"success": False, "error": "Combat not found"}
        
        combat.player_defense_mod = 2
        
        self.event_log.emit(
            "combat.defend.applied",
            {
                "session_id": session_id,
                "player_id": combat.player.id,
                "defense_mod": 2
            },
            source_system="combat",
            actor_id=combat.player.id
        )
        
        return {
            "success": True,
            "defense_mod": 2,
            "message": "You brace for the enemy's attack."
        }
    
    def use_healing_item(self, session_id: str, character: Character,
                        item_name: str = "healing potion") -> Dict[str, Any]:
        """
        Use a healing item.
        
        Simplified: restores 2d4+2 HP.
        
        Returns:
            Dict with healing result
        """
        combat = self.active_combats.get(session_id)
        if not combat:
            return {"success": False, "error": "Combat not found"}
        
        # Check if item exists in inventory (simplified check)
        has_item = any(item.name.lower() == item_name.lower() 
                      for item in character.inventory)
        
        if not has_item:
            return {"success": False, "error": f"No {item_name} found in inventory"}
        
        # Apply healing (2d4+2)
        healing_roll = self.dice_roller.roll("2d4+2")
        healing_amount = healing_roll["total"]
        
        combat.player.heal(healing_amount)
        
        self.event_log.emit(
            "combat.item.used",
            {
                "session_id": session_id,
                "character_id": character.id,
                "item": item_name,
                "healing": healing_amount,
                "new_hp": combat.player.hp
            },
            source_system="combat",
            actor_id=character.id
        )
        
        return {
            "success": True,
            "healing": healing_amount,
            "new_hp": combat.player.hp,
            "message": f"You use the {item_name} and recover {healing_amount} HP."
        }
    
    def get_combat_context(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get read-only combat context for ContextBuilder.
        
        Returns:
            Dict with combat state information, or None if no active combat
        """
        combat = self.active_combats.get(session_id)
        if not combat:
            return None
        
        return {
            "active": True,
            "session_id": session_id,
            "round": combat.round_number,
            "player_hp": combat.player.hp,
            "player_max_hp": combat.player.max_hp,
            "enemy_hp": combat.enemy.hp,
            "enemy_max_hp": combat.enemy.max_hp,
            "player_defense": combat.player.defense + combat.player_defense_mod,
            "enemy_defense": combat.enemy.defense,
            "outcome": combat.outcome.value if combat.outcome else None
        }
    
    def increment_round(self, session_id: str):
        """Increment round counter"""
        combat = self.active_combats.get(session_id)
        if combat:
            combat.round_number += 1
            # Reset temporary defense after enemy turn
            combat.player_defense_mod = 0


# Singleton access
_combat_system_instance = None

def get_combat_system() -> CombatSystem:
    """Get or create the global CombatSystem instance"""
    global _combat_system_instance
    if _combat_system_instance is None:
        _combat_system_instance = CombatSystem()
    return _combat_system_instance