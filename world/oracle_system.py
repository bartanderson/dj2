"""
Oracle System for Game Outcomes

Efficient storage and access for oracle tables with minimal overhead.
"""

from typing import Dict, List, Any, Optional
import random
from dataclasses import dataclass
from enum import Enum


class OutcomeDegree(Enum):
    """Degrees of success/failure"""
    CRITICAL_SUCCESS = "critical_success"  # Success by 5+
    SUCCESS = "success"                    # Success by 1-4
    FAILURE = "failure"                    # Fail by 1-4
    CRITICAL_FAILURE = "critical_failure"  # Fail by 5+


@dataclass
class OracleEntry:
    """Single entry in an oracle table"""
    roll_range: str  # "1-2", "3-4", etc.
    effect: str
    weight: int = 1  # For weighted random selection


class OracleTable:
    """Single oracle table with efficient lookup"""
    
    def __init__(self, name: str, entries: List[Dict[str, Any]]):
        self.name = name
        self.entries = [OracleEntry(**entry) for entry in entries]
        self._lookup_cache = {}  # Cache for compiled lookups
        self._compile_lookups()
    
    def _compile_lookups(self):
        """Compile roll ranges into efficient lookup structure"""
        for entry in self.entries:
            # Parse roll range "1-2" into (1, 2)
            if "-" in entry.roll_range:
                start, end = entry.roll_range.split("-")
                start_num, end_num = int(start), int(end)
            else:
                start_num = end_num = int(entry.roll_range)
            
            # Cache the range for fast lookup
            self._lookup_cache[(start_num, end_num)] = entry
    
    def roll(self, die_sides: int = 12) -> OracleEntry:
        """Roll on this table and return the result"""
        roll = random.randint(1, die_sides)
        
        # Find matching entry using compiled cache
        for (start, end), entry in self._lookup_cache.items():
            if start <= roll <= end:
                return entry
        
        # Fallback to first entry if no match
        return self.entries[0]
    
    def lookup(self, roll: int) -> OracleEntry:
        """Look up result for a specific roll"""
        for (start, end), entry in self._lookup_cache.items():
            if start <= roll <= end:
                return entry
        
        # Fallback to first entry if no match
        return self.entries[0]


class OracleSystem:
    """Main oracle system with efficient storage and access"""
    
    def __init__(self):
        self.tables: Dict[str, OracleTable] = {}
        self.degrees_cache: Dict[str, Dict[OutcomeDegree, OracleEntry]] = {}
    
    def load_table(self, name: str, entries: List[Dict[str, Any]]):
        """Load an oracle table"""
        self.tables[name] = OracleTable(name, entries)
    
    def load_degree_table(self, name: str, degree_entries: Dict[str, List[Dict[str, Any]]]):
        """Load a table with different entries for each degree"""
        self.degrees_cache[name] = {}
        for degree_str, entries in degree_entries.items():
            degree = OutcomeDegree(degree_str)
            self.degrees_cache[name][degree] = OracleTable(f"{name}_{degree_str}", entries)
    
    def roll_table(self, table_name: str, die_sides: int = 12) -> OracleEntry:
        """Roll on a specific table"""
        if table_name not in self.tables:
            raise ValueError(f"Unknown table: {table_name}")
        return self.tables[table_name].roll(die_sides)
    
    def roll_for_degree(self, table_name: str, degree: OutcomeDegree, die_sides: int = 12) -> OracleEntry:
        """Roll on table based on outcome degree"""
        if table_name not in self.degrees_cache:
            raise ValueError(f"Unknown degree table: {table_name}")
        if degree not in self.degrees_cache[table_name]:
            raise ValueError(f"Unknown degree: {degree}")
        return self.degrees_cache[table_name][degree].roll(die_sides)
    
    def get_outcome(self, table_name: str, margin: int) -> OracleEntry:
        """Get outcome based on exact margin (success by X or fail by X)"""
        # Determine degree from margin
        if margin >= 5:
            degree = OutcomeDegree.CRITICAL_SUCCESS
        elif margin >= 1:
            degree = OutcomeDegree.SUCCESS
        elif margin >= -4:
            degree = OutcomeDegree.FAILURE
        else:
            degree = OutcomeDegree.CRITICAL_FAILURE
        
        # Roll on appropriate table
        return self.roll_for_degree(table_name, degree)


# Precompiled oracle system for efficient runtime access
class OracleSystemCompiled:
    """Precompiled oracle system with dictionaries for O(1) lookup"""
    
    def __init__(self, table_data: Dict[str, Any]):
        self.tables: Dict[str, Dict[int, OracleEntry]] = {}
        self.degree_tables: Dict[str, Dict[OutcomeDegree, Dict[int, OracleEntry]]] = {}
        self._compile_tables(table_data)
    
    def _compile_tables(self, table_data: Dict[str, Any]):
        """Compile table data into efficient dictionaries"""
        for table_name, table_def in table_data.items():
            if isinstance(table_def, dict) and "tables" in table_def:
                # Degree-based table
                self.degree_tables[table_name] = {}
                for degree_str, entries in table_def["tables"].items():
                    degree = OutcomeDegree(degree_str)
                    compiled = self._compile_entries(entries)
                    self.degree_tables[table_name][degree] = compiled
            elif isinstance(table_def, list):
                # Simple table
                compiled = self._compile_entries(table_def)
                self.tables[table_name] = compiled
    
    def _compile_entries(self, entries: List[Dict[str, Any]]) -> Dict[int, OracleEntry]:
        """Compile entries into lookup dictionary"""
        lookup = {}
        for entry in entries:
            roll_range = entry["roll"]
            if "-" in roll_range:
                start, end = roll_range.split("-")
                start_num, end_num = int(start), int(end)
            else:
                start_num = end_num = int(roll_range)
            
            oracle_entry = OracleEntry(
                roll_range=roll_range,
                effect=entry["effect"],
                weight=entry.get("weight", 1)
            )
            
            # Fill in all numbers in range
            for i in range(start_num, end_num + 1):
                lookup[i] = oracle_entry
        
        return lookup
    
    def roll_table(self, table_name: str, die_sides: int = 12) -> OracleEntry:
        """Roll on a specific table - O(1) lookup"""
        if table_name not in self.tables:
            raise ValueError(f"Unknown table: {table_name}")
        
        roll = random.randint(1, die_sides)
        return self.tables[table_name].get(roll, list(self.tables[table_name].values())[0])
    
    def roll_for_degree(self, table_name: str, degree: OutcomeDegree, die_sides: int = 12) -> OracleEntry:
        """Roll on table based on outcome degree - O(1) lookup"""
        if table_name not in self.degree_tables:
            raise ValueError(f"Unknown degree table: {table_name}")
        if degree not in self.degree_tables[table_name]:
            raise ValueError(f"Unknown degree: {degree}")
        
        roll = random.randint(1, die_sides)
        return self.degree_tables[table_name][degree].get(roll, list(self.degree_tables[table_name][degree].values())[0])
    
    def get_outcome(self, table_name: str, margin: int) -> OracleEntry:
        """Get outcome based on exact margin - O(1) lookup"""
        # Determine degree from margin
        if margin >= 5:
            degree = OutcomeDegree.CRITICAL_SUCCESS
        elif margin >= 1:
            degree = OutcomeDegree.SUCCESS
        elif margin >= -4:
            degree = OutcomeDegree.FAILURE
        else:
            degree = OutcomeDegree.CRITICAL_FAILURE
        
        # Roll on appropriate table
        return self.roll_for_degree(table_name, degree)


# Example usage and loading
def load_oracle_system(yaml_path: str) -> OracleSystemCompiled:
    """Load oracle system from YAML file"""
    import yaml
    
    with open(yaml_path, 'r') as f:
        table_data = yaml.safe_load(f)
    
    return OracleSystemCompiled(table_data)


# Preload common oracle tables for efficient runtime access
COMMON_ORACLE_TABLES = {
    "combat_critical_hits": {
        "tables": {
            "slashing": [
                {"roll": "1-2", "effect": "Deep wound - target bleeds 1d4 per round"},
                {"roll": "3-4", "effect": "Disarm - target drops weapon"},
                {"roll": "5-6", "effect": "Sunder armor - armor AC reduced by 2"},
                {"roll": "7-8", "effect": "Cleave - hit additional target nearby"},
                {"roll": "9-10", "effect": "Vicious wound - target must make CON save or fall prone"},
                {"roll": "11-12", "effect": "Brutal impact - target pushed 1d6 feet"}
            ],
            "bludgeoning": [
                {"roll": "1-2", "effect": "Concussive - target stunned for 1 round"},
                {"roll": "3-4", "effect": "Knockback - target pushed 2d6 feet"},
                {"roll": "5-6", "effect": "Break bone - target disadvantage on STR checks"},
                {"roll": "7-8", "effect": "Overwhelming force - target knocked prone"},
                {"roll": "9-10", "effect": "Shatter guard - target can't use reactions"},
                {"roll": "11-12", "effect": "Brutal blow - target must save or be dazed"}
            ],
            "piercing": [
                {"roll": "1-2", "effect": "Vital strike - double damage dice"},
                {"roll": "3-4", "effect": "Pin - target restrained until freed"},
                {"roll": "5-6", "effect": "Rupture - target bleeds 1d6 per round"},
                {"roll": "7-8", "effect": "Precise - target loses 1d4 next turn"},
                {"roll": "9-10", "effect": "Impale - target stuck on weapon, can't move"},
                {"roll": "11-12", "effect": "Fatal aim - target must save or be killed"}
            ]
        }
    },
    "combat_fumbles": {
        "tables": {
            "general": [
                {"roll": "1-2", "effect": "Weapon stuck - lose action next round"},
                {"roll": "3-4", "effect": "Off balance - prone and disadvantage"},
                {"roll": "5-6", "effect": "Disarmed - weapon falls 1d6 feet away"},
                {"roll": "7-8", "effect": "Exposed - ally gains advantage against you"},
                {"roll": "9-10", "effect": "Struck - hit by attack of opportunity"},
                {"roll": "11-12", "effect": "Fatigued - disadvantage on next attack"}
            ]
        }
    },
    "spell_manifestation": {
        "tables": {
            "evocation": [
                {"roll": "critical_success", "effect": "The spell erupts with overwhelming power, exceeding expectations"},
                {"roll": "success", "effect": "The spell functions as intended, with standard effects"},
                {"roll": "failure", "effect": "The spell fizzles weakly, producing minimal effect"},
                {"roll": "critical_failure", "effect": "The spell backfires, affecting caster or nearby allies"}
            ]
        }
    },
    "social_outcomes": {
        "tables": {
            "persuasion": [
                {"roll": "critical_success", "effect": "NPC becomes ally, offers help and resources"},
                {"roll": "success", "effect": "NPC agrees to cooperate, provides information"},
                {"roll": "failure", "effect": "NPC refuses but remains neutral"},
                {"roll": "critical_failure", "effect": "NPC becomes hostile, may report to authorities"}
            ],
            "intimidation": [
                {"roll": "critical_success", "effect": "NPC complies out of fear, provides what you want"},
                {"roll": "success", "effect": "NPC complies reluctantly, may seek revenge later"},
                {"roll": "failure", "effect": "NPC resists but doesn't attack"},
                {"roll": "critical_failure", "effect": "NPC attacks or calls for help"}
            ]
        }
    }
}

# Global oracle system instance for efficient runtime access
_oracle_system = None

def get_oracle_system() -> OracleSystemCompiled:
    """Get or create the global oracle system"""
    global _oracle_system
    if _oracle_system is None:
        _oracle_system = OracleSystemCompiled(COMMON_ORACLE_TABLES)
    return _oracle_system
