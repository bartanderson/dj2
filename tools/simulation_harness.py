"""
Simulation Harness for Automated Testing

This harness allows us to:
1. Pass real data (characters, monsters, encounters)
2. Test individual systems in isolation
3. See what happens with real outcomes
4. Enable iterative balance testing
"""

import random
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
from world.oracle_system import get_oracle_system, OutcomeDegree


class SimulationResult(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"


@dataclass
class SimulationMetrics:
    """Metrics collected from a simulation run"""
    total_runs: int = 0
    successes: int = 0
    failures: int = 0
    partials: int = 0
    average_roll: float = 0.0
    min_roll: int = 0
    max_roll: int = 0
    custom_metrics: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.custom_metrics is None:
            self.custom_metrics = {}
    
    def add_roll(self, roll: int):
        """Add a dice roll to the metrics"""
        if self.min_roll == 0:
            self.min_roll = roll
            self.max_roll = roll
        else:
            self.min_roll = min(self.min_roll, roll)
            self.max_roll = max(self.max_roll, roll)
        
        # Update average
        total = self.average_roll * (self.total_runs - 1) + roll
        self.total_runs += 1
        self.average_roll = total / self.total_runs
    
    def add_result(self, result: SimulationResult):
        """Add a simulation result"""
        if result == SimulationResult.SUCCESS:
            self.successes += 1
        elif result == SimulationResult.FAILURE:
            self.failures += 1
        else:
            self.partials += 1
    
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_runs == 0:
            return 0.0
        return self.successes / self.total_runs
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for reporting"""
        return {
            "total_runs": self.total_runs,
            "successes": self.successes,
            "failures": self.failures,
            "partials": self.partials,
            "success_rate": self.success_rate(),
            "average_roll": self.average_roll,
            "min_roll": self.min_roll,
            "max_roll": self.max_roll,
            "custom_metrics": self.custom_metrics,
        }


class DiceRoller:
    """Simple dice roller for simulations"""
    
    @staticmethod
    def roll(dice_string: str, advantage: bool = False, disadvantage: bool = False) -> Dict[str, Any]:
        """
        Roll dice with optional advantage/disadvantage
        
        Args:
            dice_string: Format like "2d6+3" or "d20"
            advantage: Roll 2d20 take higher (for d20 rolls)
            disadvantage: Roll 2d20 take lower (for d20 rolls)
        
        Returns:
            Dict with 'rolls', 'total', 'modifier', 'advantage_applied'
        """
        try:
            import re
            
            if "d" not in dice_string:
                return {"error": "Invalid dice format", "rolls": [], "total": 0}
            
            # Parse dice string with regex: (\d*)d(\d+)([+-]\d+)?
            match = re.match(r'(\d*)d(\d+)([+-]\d+)?', dice_string)
            if not match:
                return {"error": f"Cannot parse dice string: {dice_string}", "rolls": [], "total": 0}
            
            num_dice_str, die_sides_str, modifier_str = match.groups()
            num_dice = int(num_dice_str) if num_dice_str else 1
            die_sides = int(die_sides_str)
            modifier = int(modifier_str) if modifier_str else 0
            
            # Roll dice
            rolls = [random.randint(1, die_sides) for _ in range(num_dice)]
            
            # Apply advantage/disadvantage for d20
            advantage_applied = False
            if die_sides == 20 and num_dice == 1:
                if advantage:
                    extra_roll = random.randint(1, 20)
                    rolls = [max(rolls[0], extra_roll)]
                    advantage_applied = True
                elif disadvantage:
                    extra_roll = random.randint(1, 20)
                    rolls = [min(rolls[0], extra_roll)]
                    advantage_applied = True
            
            total = sum(rolls) + modifier
            
            return {
                "rolls": rolls,
                "total": total,
                "modifier": modifier,
                "advantage_applied": advantage_applied,
                "dice_string": dice_string,
            }
        
        except Exception as e:
            return {"error": str(e), "rolls": [], "total": 0}


class CharacterPersona:
    """Persona-driven character for simulated playtesting"""
    
    def __init__(self, name: str, personality: str, decision_bias: str):
        self.name = name
        self.personality = personality
        self.decision_bias = decision_bias  # "aggressive", "cautious", "diplomatic", "creative"
    
    def make_decision(self, options: List[str], context: Dict[str, Any]) -> str:
        """Make a decision based on persona"""
        if not options:
            return "no_action"
        
        # Simple decision logic based on personality
        if self.decision_bias == "aggressive":
            # Prefer combat options
            combat_options = [o for o in options if "fight" in o.lower() or "attack" in o.lower()]
            if combat_options:
                return random.choice(combat_options)
        
        elif self.decision_bias == "cautious":
            # Prefer safe options
            safe_options = [o for o in options if "flee" in o.lower() or "hide" in o.lower()]
            if safe_options:
                return random.choice(safe_options)
        
        elif self.decision_bias == "diplomatic":
            # Prefer social options
            social_options = [o for o in options if "parley" in o.lower() or "talk" in o.lower()]
            if social_options:
                return random.choice(social_options)
        
        # Default: random choice
        return random.choice(options)


class SimulationHarness:
    """Main simulation harness for testing game systems"""
    
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)
        self.dice_roller = DiceRoller()
        self.metrics = SimulationMetrics()
    
    def simulate_combat_encounter(
        self,
        party: List[Dict[str, Any]],
        monsters: List[Dict[str, Any]],
        num_runs: int = 100
    ) -> SimulationMetrics:
        """
        Simulate a combat encounter multiple times
        
        Args:
            party: List of player characters with stats
            monsters: List of monsters with stats
            num_runs: Number of times to simulate
        
        Returns:
            SimulationMetrics with outcomes
        """
        metrics = SimulationMetrics()
        
        for run in range(num_runs):
            # Simple combat simulation - simulate rounds until one side is defeated
            result = self._simulate_simple_combat(party, monsters)
            metrics.add_result(result)
            
            # Record some rolls for metrics
            roll = random.randint(1, 20)
            metrics.add_roll(roll)
        
        return metrics
    
    def _simulate_simple_combat(
        self,
        party: List[Dict[str, Any]],
        monsters: List[Dict[str, Any]]
    ) -> SimulationResult:
        """
        Simple combat simulation for testing with degrees of success
        
        This simulates combat rounds where each side attacks based on their stats
        and tracks degrees of success/failure for narrative consequences
        """
        # Calculate party stats
        party_hp = sum(char.get("hp", 10) for char in party)
        party_ac = sum(char.get("ac", 12) for char in party) / len(party) if party else 12
        party_damage = sum(self._parse_damage(char.get("damage", "1d6")) for char in party)
        
        # Calculate monster stats
        monster_hp = sum(monster.get("hp", 5) for monster in monsters)
        monster_ac = sum(monster.get("ac", 13) for monster in monsters) / len(monsters) if monsters else 13
        monster_damage = sum(self._parse_damage(monster.get("damage", "1d4+1")) for monster in monsters)
        
        # Simulate combat rounds
        rounds = 0
        max_rounds = 20  # Prevent infinite loops
        
        while party_hp > 0 and monster_hp > 0 and rounds < max_rounds:
            rounds += 1
            
            # Party attacks monsters
            for char in party:
                attack_roll = random.randint(1, 20)
                if attack_roll >= monster_ac:  # Hit
                    damage = self._roll_damage(char.get("damage", "1d6"))
                    monster_hp -= damage
            
            # Check if monsters are defeated
            if monster_hp <= 0:
                return SimulationResult.SUCCESS
            
            # Monsters attack party
            for monster in monsters:
                attack_roll = random.randint(1, 20)
                if attack_roll >= party_ac:  # Hit
                    damage = self._roll_damage(monster.get("damage", "1d4+1"))
                    party_hp -= damage
        
        # If we reach max rounds or party is defeated
        if party_hp <= 0:
            return SimulationResult.FAILURE
        else:
            # Stalemate or drawn out fight - partial success
            return SimulationResult.PARTIAL
    
    def _parse_damage(self, damage_string: str) -> int:
        """Parse damage string and return average damage"""
        # Simple parsing for "1d6+2" format
        if "+" in damage_string:
            parts = damage_string.split("+")
        elif "-" in damage_string:
            parts = damage_string.split("-")
        else:
            parts = [damage_string]
        
        dice_part = parts[0]
        modifier = int(parts[1]) if len(parts) > 1 else 0
        
        # Parse dice (e.g., "1d6" -> average 3.5)
        if "d" in dice_part:
            num_dice, die_sides = dice_part.split("d")
            num_dice = int(num_dice) if num_dice else 1
            die_sides = int(die_sides)
            average_damage = (num_dice * (die_sides + 1)) / 2
        else:
            average_damage = int(dice_part)
        
        return int(average_damage + modifier)
    
    def _roll_damage(self, damage_string: str) -> int:
        """Roll damage and return total"""
        result = self.dice_roller.roll(damage_string)
        return result.get("total", 0)
    
    def simulate_skill_check(
        self,
        ability_score: int,
        proficiency_bonus: int,
        target_number: int,
        num_runs: int = 100
    ) -> SimulationMetrics:
        """
        Simulate a skill check multiple times with degrees of success and oracle outcomes
        
        Args:
            ability_score: Character's ability score (e.g., 16 for STR)
            proficiency_bonus: Proficiency bonus (e.g., 2 for level 1)
            target_number: Target number to beat (e.g., 14 for medium)
            num_runs: Number of times to simulate
        
        Returns:
            SimulationMetrics with success rate and degrees
        """
        metrics = SimulationMetrics()
        oracle = get_oracle_system()
        
        # Calculate ability modifier
        ability_modifier = (ability_score - 10) // 2
        
        for run in range(num_runs):
            # Roll d20 + ability modifier + proficiency bonus
            roll_result = self.dice_roller.roll("d20")
            total = roll_result["total"] + ability_modifier + proficiency_bonus
            margin = total - target_number
            
            metrics.add_roll(roll_result["total"])
            
            # Determine degree of success based on margin
            if margin >= 5:
                # Critical success - special effect, boon, or narrative control
                metrics.add_result(SimulationResult.SUCCESS)
                metrics.custom_metrics["critical_successes"] = metrics.custom_metrics.get("critical_successes", 0) + 1
                
                # Get oracle outcome for critical success
                outcome = oracle.get_outcome("social_outcomes", margin)
                metrics.custom_metrics["critical_outcomes"] = metrics.custom_metrics.get("critical_outcomes", [])
                if isinstance(metrics.custom_metrics["critical_outcomes"], list):
                    metrics.custom_metrics["critical_outcomes"].append(outcome.effect)
                else:
                    metrics.custom_metrics["critical_outcomes"] = [outcome.effect]
                    
            elif margin >= 0:
                # Success - normal success
                metrics.add_result(SimulationResult.SUCCESS)
                metrics.custom_metrics["successes"] = metrics.custom_metrics.get("successes", 0) + 1
                
                # Get oracle outcome for success
                outcome = oracle.get_outcome("social_outcomes", margin)
                metrics.custom_metrics["success_outcomes"] = metrics.custom_metrics.get("success_outcomes", [])
                if isinstance(metrics.custom_metrics["success_outcomes"], list):
                    metrics.custom_metrics["success_outcomes"].append(outcome.effect)
                else:
                    metrics.custom_metrics["success_outcomes"] = [outcome.effect]
                    
            elif margin >= -4:
                # Failure - normal failure, but something might still happen
                metrics.add_result(SimulationResult.PARTIAL)
                metrics.custom_metrics["failures"] = metrics.custom_metrics.get("failures", 0) + 1
                
                # Get oracle outcome for failure
                outcome = oracle.get_outcome("social_outcomes", margin)
                metrics.custom_metrics["failure_outcomes"] = metrics.custom_metrics.get("failure_outcomes", [])
                if isinstance(metrics.custom_metrics["failure_outcomes"], list):
                    metrics.custom_metrics["failure_outcomes"].append(outcome.effect)
                else:
                    metrics.custom_metrics["failure_outcomes"] = [outcome.effect]
                    
            else:
                # Critical failure (fail by 5+) - complication, extra bad
                metrics.add_result(SimulationResult.FAILURE)
                metrics.custom_metrics["critical_failures"] = metrics.custom_metrics.get("critical_failures", 0) + 1
                
                # Get oracle outcome for critical failure
                outcome = oracle.get_outcome("social_outcomes", margin)
                metrics.custom_metrics["critical_failure_outcomes"] = metrics.custom_metrics.get("critical_failure_outcomes", [])
                if isinstance(metrics.custom_metrics["critical_failure_outcomes"], list):
                    metrics.custom_metrics["critical_failure_outcomes"].append(outcome.effect)
                else:
                    metrics.custom_metrics["critical_failure_outcomes"] = [outcome.effect]
        
        # Add custom metrics
        metrics.custom_metrics["ability_score"] = ability_score
        metrics.custom_metrics["ability_modifier"] = ability_modifier
        metrics.custom_metrics["proficiency_bonus"] = proficiency_bonus
        metrics.custom_metrics["target_number"] = target_number
        
        return metrics
    
    def simulate_encounter_generation(
        self,
        party_level: int,
        difficulty: str,
        num_runs: int = 100
    ) -> SimulationMetrics:
        """
        Simulate encounter generation multiple times
        
        Args:
            party_level: Level of the party
            difficulty: "easy", "medium", "hard", "deadly"
            num_runs: Number of times to simulate
        
        Returns:
            SimulationMetrics with encounter stats
        """
        metrics = SimulationMetrics()
        
        # Difficulty modifiers from OG System
        difficulty_mods = {
            "easy": -2,
            "medium": 0,
            "hard": 2,
            "deadly": 4,
        }
        
        difficulty_mod = difficulty_mods.get(difficulty, 0)
        target_cr = party_level + difficulty_mod
        
        # Load monster data to get valid CR range
        try:
            from world import dnd_data
            monsters = dnd_data.get_monsters()
            available_crs = [m.get("cr", 0) for m in monsters.values()]
            min_cr = min(available_crs) if available_crs else 0
            max_cr = max(available_crs) if available_crs else 20
        except:
            # Fallback if data not available
            min_cr, max_cr = 0, 20
        
        # Adjust target CR to be within available range
        if target_cr < min_cr:
            target_cr = min_cr
        elif target_cr > max_cr:
            target_cr = max_cr
        
        for run in range(num_runs):
            # Generate CR within reasonable range of target
            # Use a range that allows for variation but stays appropriate
            cr_range = max(1, abs(target_cr - min_cr) // 2)
            cr = random.randint(max(min_cr, target_cr - cr_range), 
                               min(max_cr, target_cr + cr_range))
            metrics.add_roll(cr)
            
            # Check if appropriate for difficulty (within 2 CR of target)
            if abs(cr - target_cr) <= 2:
                metrics.add_result(SimulationResult.SUCCESS)
            else:
                metrics.add_result(SimulationResult.PARTIAL)
        
        metrics.custom_metrics["party_level"] = party_level
        metrics.custom_metrics["difficulty"] = difficulty
        metrics.custom_metrics["target_cr"] = target_cr
        metrics.custom_metrics["cr_range"] = f"{min_cr}-{max_cr}"
        
        return metrics
    
    def print_report(self, metrics: SimulationMetrics, title: str = "Simulation Report"):
        """Print a formatted report of simulation metrics"""
        print(f"\n{'='*60}")
        print(f"{title}")
        print(f"{'='*60}")
        print(f"Total Runs: {metrics.total_runs}")
        print(f"Successes: {metrics.successes} ({metrics.success_rate()*100:.1f}%)")
        print(f"Failures: {metrics.failures}")
        print(f"Partials: {metrics.partials}")
        print(f"Average Roll: {metrics.average_roll:.2f}")
        print(f"Min Roll: {metrics.min_roll}")
        print(f"Max Roll: {metrics.max_roll}")
        
        if metrics.custom_metrics:
            print(f"\nCustom Metrics:")
            for key, value in metrics.custom_metrics.items():
                print(f"  {key}: {value}")
        
        print(f"{'='*60}\n")


def main():
    """Example usage of the simulation harness"""
    print("Simulation Harness - Example Usage")
    print("="*60)
    
    # Create harness with fixed seed for reproducible results
    harness = SimulationHarness(seed=42)
    
    # Example 1: Simulate skill check
    print("\n1. Simulating Skill Check (STR 16, Prof +2, TN 14)")
    metrics = harness.simulate_skill_check(
        ability_score=16,
        proficiency_bonus=2,
        target_number=14,
        num_runs=1000
    )
    harness.print_report(metrics, "Skill Check Simulation")
    
    # Example 2: Simulate combat encounter
    print("\n2. Simulating Combat Encounter")
    party = [
        {"name": "Fighter", "hp": 12, "ac": 16},
        {"name": "Wizard", "hp": 8, "ac": 12},
    ]
    monsters = [
        {"name": "Goblin", "hp": 5, "ac": 13},
        {"name": "Goblin", "hp": 5, "ac": 13},
    ]
    metrics = harness.simulate_combat_encounter(party, monsters, num_runs=100)
    harness.print_report(metrics, "Combat Encounter Simulation")
    
    # Example 3: Simulate encounter generation
    print("\n3. Simulating Encounter Generation")
    metrics = harness.simulate_encounter_generation(
        party_level=3,
        difficulty="medium",
        num_runs=100
    )
    harness.print_report(metrics, "Encounter Generation Simulation")
    
    print("\nSimulation harness ready for use!")
    print("Use this to test individual systems and collect metrics.")


if __name__ == "__main__":
    main()
