
# dnd_data.py - replaces old dnd_data.py interface with og_system JSON loading

"""
Object‑oriented access to OG System JSON data.
Loads from og_system JSON files, provides same interface as dnd_data.py
"""

import difflib
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional, Any, Union

logger = logging.getLogger(__name__)

# Get the directory where this file (og_data.py) lives
_BASE_DIR = Path(__file__).parent
OG_SYSTEM_DIR = _BASE_DIR.parent / "og_system"

# ----------------------------------------------------------------------
# JSON Loading Helpers
# ----------------------------------------------------------------------
_og_cache = {}

def _load_og_json(filename: str) -> dict:
    """Load and cache OG system JSON files"""
    if filename in _og_cache:
        return _og_cache[filename]
    
    path = OG_SYSTEM_DIR / filename
    if not path.exists():
        # Try with number prefix
        for p in OG_SYSTEM_DIR.glob(f"*_{filename}"):
            path = p
            break
    
    if not path.exists():
        logger.error(f"OG System file not found: {filename}")
        return {}
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    _og_cache[filename] = data
    return data

def _get_core_data() -> dict:
    """Load 01_core.json - attributes, skills, combat, progression"""
    return _load_og_json("01_core.json")

def _get_classes_data() -> dict:
    """Load 02_classes.json - all class definitions"""
    return _load_og_json("02_classes.json")

def _get_races_data() -> dict:
    """Load 03_races.json - all race definitions"""
    return _load_og_json("03_races.json")

def _get_magic_data() -> dict:
    """Load 04_magic.json - spell schools"""
    return _load_og_json("04_magic.json")

def _get_equipment_data() -> dict:
    """Load 05_equipment.json - weapons, gear, wealth tiers"""
    return _load_og_json("05_equipment.json")

def _get_monsters_data() -> dict:
    """Load 06_monsters.json - bestiary"""
    return _load_og_json("06_monsters.json")

def _get_encounter_data() -> dict:
    """Load 07_encounter.json - encounter balance and AI protocol"""
    return _load_og_json("07_encounter.json")

def _get_exploration_data() -> dict:
    """Load 08_exploration.json - state machines, procedures, tables"""
    return _load_og_json("08_exploration.json")

#---9-13 social, crafting, settlement, engine, index
def _get_campaign_data() -> dict:
    """Load 14_campaign.json - world layers, factions, quests, time"""
    return _load_og_json("14_campaign.json")
#---15-16 session, content packs
def _get_player_narrative_data() -> dict:
    """Load 17_player_narrative.json - backstory framework, connections, revelations"""
    return _load_og_json("17_player_narrative.json")
#---18-19 consequence engine, revelation system

# ----------------------------------------------------------------------
# Attribute (replaces AbilityScore)
# ----------------------------------------------------------------------
class Attribute:
    def __init__(self, key: str, data: dict):
        self.key = key
        self.name = data.get("name", key)
        self.abbreviation = data.get("abbreviation", key[:1].upper())
        self.description = data.get("description", "")
    
    @property
    def lower_name(self) -> str:
        return self.name.lower()
    
    @classmethod
    def all(cls) -> List["Attribute"]:
        core = _get_core_data()
        attrs = core.get("abilities") or core.get("core_mechanics", {}).get("attributes", {})
        return [cls(k, v) for k, v in attrs.items()]

    @classmethod
    def get(cls, key: str) -> Optional["Attribute"]:
        core = _get_core_data()
        attrs = core.get("abilities") or core.get("core_mechanics", {}).get("attributes", {})
        if key in attrs:
            return cls(key, attrs[key])
        for k, v in attrs.items():
            if v.get("name", "").lower() == key.lower():
                return cls(k, v)
        return None

# ----------------------------------------------------------------------
# Skill (OG System has 6 skills)
# ----------------------------------------------------------------------
class Skill:
    """OG System skill: Survival, Lore, Social, Craft, Stealth, Athletics"""
    
    def __init__(self, key: str, data: dict):
        self.key = key
        self.name = data.get("name", key.capitalize())
        self.covers = data.get("covers", [])
        self.typical_tn = data.get("typical_tn", "12")
        self.max_rank = data.get("max_rank", 3)
        self.starting_ranks = data.get("starting_ranks", 0)
    
    @classmethod
    def all(cls) -> List['Skill']:
        core = _get_core_data()
        skills = core.get("skills", {})
        return [cls(k, v) for k, v in skills.items()]
    
    @classmethod
    def get(cls, name: str) -> Optional['Skill']:
        core = _get_core_data()
        skills = core.get("skills", {})
        # Try by key
        if name.lower() in skills:
            return cls(name.lower(), skills[name.lower()])
        # Try by name
        for k, v in skills.items():
            if v.get("name", "").lower() == name.lower():
                return cls(k, v)
        return None

# ----------------------------------------------------------------------
# Race
# ----------------------------------------------------------------------
class Race:
    def __init__(self, key: str, data: dict):
        self.key = key
        self.name = data.get("name", key.capitalize())
        # New schema uses `ability_bonus`; old used `mechanical_bonus`.
        self.ability_bonus = data.get("ability_bonus", {}) or {}
        self.mechanical_bonus = data.get("mechanical_bonus", {})  # legacy, may be empty
        self.traits = data.get("traits", data.get("knacks", []))
        self.knacks = self.traits  # legacy alias
        self.tags = data.get("tags", [])
    
    @property
    def index(self) -> str:
        return self.key
    
    def subraces(self) -> List['Race']:
        """Return subraces derived from the subrace registry for this race."""
        results = []
        for sr in _subraces.values():
            if sr["parent"].lower() == self.key.lower():
                subrace = Race(sr["name"], {
                    "name": sr["name"],
                    "ability_bonus": {"fixed": sr["bonuses"]},
                    "traits": [],
                })
                results.append(subrace)
        return results

    def fixed_bonuses(self) -> Dict[str, int]:
        return dict(self.ability_bonus.get("fixed") or {})

    def choice_spec(self) -> Optional[dict]:
        spec = self.ability_bonus.get("choose")
        return dict(spec) if spec else None

    def apply_choices(self, selected: List[str]) -> Dict[str, int]:
        """Validate choices and return the full bonus dict to apply."""
        bonuses = self.fixed_bonuses()
        spec = self.choice_spec()
        if spec:
            if len(selected) != spec["count"]:
                raise ValueError(
                    f"{self.name} requires exactly {spec['count']} "
                    f"choice(s) from {spec['from']}"
                )
            # Reject duplicates: each slot must pick a different ability
            if len(set(selected)) != len(selected):
                raise ValueError(
                    f"{self.name} choices must be unique; "
                    f"duplicates not allowed"
                )
            for ab in selected:
                if ab not in spec["from"]:
                    raise ValueError(
                        f"{ab} not a valid choice for {self.name}; "
                        f"pick from {spec['from']}"
                    )
                bonuses[ab] = bonuses.get(ab, 0) + spec["each"]
        elif selected:
            raise ValueError(f"{self.name} has no ability choice")
        return bonuses
    
    @classmethod
    def all(cls) -> List['Race']:
        data = _get_races_data()
        races = data.get("races", {})
        return [cls(k, v) for k, v in races.items()]
    
    @classmethod
    def get(cls, key: str) -> Optional['Race']:
        data = _get_races_data()
        races = data.get("races", {})
        if key.lower() in races:
            return cls(key.lower(), races[key.lower()])
        # Try by name
        for k, v in races.items():
            if v.get("name", "").lower() == key.lower():
                return cls(k, v)
        return None

# ----------------------------------------------------------------------
# Class
# ----------------------------------------------------------------------
class OGClass:
    def __init__(self, key: str, data: dict):
        self.key = key
        self.name = data.get("name", key.capitalize())
        self.hp_per_level = data.get("hp_per_level", 2)
        self.sp_per_level = data.get("sp_per_level", 0)
        self.core_mechanic = data.get("core_mechanic", {})
        self.starting_gear = data.get("starting_gear", [])
        self.subclasses = data.get("subclasses", {})
        self.capstones = data.get("capstones", {})

        self.save_proficiencies = list(data.get("save_proficiencies") or [])
        self.spellcasting_ability = data.get("spellcasting_ability")
        self.requires_casting_check = bool(data.get("requires_casting_check", False))
        self.initiative_proficient = bool(data.get("initiative_proficient", False))
        self.turn_undead = data.get("turn_undead")        # dict or None
        self.resource_model = data.get("resource_model")  # dict or None

        if not self.save_proficiencies:
            logger.warning(
                "OGClass %r has no save_proficiencies; add to 02_classes.json", self.name
            )
        if self.sp_per_level > 0 and self.spellcasting_ability is None:
            logger.warning(
                "OGClass %r has sp_per_level=%d but no spellcasting_ability",
                self.name, self.sp_per_level,
            )
            
    @property
    def index(self) -> str:
        return self.key
    
    @property
    def hit_die(self) -> int:
        """Return effective hit die (hp_per_level * 4 roughly equivalent)"""
        return self.hp_per_level * 4
    
    def skill_choices(self) -> Dict[str, Any]:
        """OG System: 3 skills at rank 1 to start"""
        core = _get_core_data()
        skills = list(core.get("skills", {}).keys())
        return {
            "choose": 3,
            "from": [Skill(k, {"name": k.capitalize()}) for k in skills]
        }
    
    @classmethod
    def all(cls) -> List['OGClass']:
        data = _get_classes_data()
        classes = data.get("classes", {})
        return [cls(k, v) for k, v in classes.items()]
    
    @classmethod
    def get(cls, key: str) -> Optional['OGClass']:
        data = _get_classes_data()
        classes = data.get("classes", {})
        if key.lower() in classes:
            return cls(key.lower(), classes[key.lower()])
        # Try by name
        for k, v in classes.items():
            if v.get("name", "").lower() == key.lower():
                return cls(k, v)
        return None

# ----------------------------------------------------------------------
# Proficiency (compatibility layer)
# ----------------------------------------------------------------------
class Proficiency:
    """OG System doesn't have proficiencies like 5e, but we need compatibility"""
    
    def __init__(self, name: str, prof_type: str = "skill"):
        self.name = name
        self.type = prof_type
        self.reference = None
    
    @classmethod
    def get(cls, key: str) -> Optional['Proficiency']:
        # Check if it's a skill
        skill = Skill.get(key)
        if skill:
            return cls(skill.name, "Skills")
        return None
    
    @classmethod
    def all(cls) -> List['Proficiency']:
        return [cls(s.name, "Skills") for s in Skill.all()]

# ----------------------------------------------------------------------
# Trait (compatibility - OG System uses knacks)
# ----------------------------------------------------------------------
class Trait:
    """OG System knacks treated as traits for compatibility"""
    
    def __init__(self, name: str, desc: str = ""):
        self.name = name
        self.desc = [desc] if desc else []
        self.index = name.lower().replace(" ", "_")
    
    @classmethod
    def get(cls, key: str) -> Optional['Trait']:
        # Search in race knacks
        for race in Race.all():
            for knack in race.knacks:
                if knack.lower() == key.lower() or knack.lower().replace(" ", "_") == key.lower():
                    return cls(knack, f"Racial knack: {knack}")
        return None
    
    @classmethod
    def all(cls) -> List['Trait']:
        traits = []
        for race in Race.all():
            for knack in race.knacks:
                traits.append(cls(knack, f"Racial knack: {knack}"))
        return traits

# ----------------------------------------------------------------------
# Convenience functions for dropdown lists (same interface as dnd_data)
# ----------------------------------------------------------------------

def get_race_list() -> List[str]:
    """Return list of race names"""
    return [r.name for r in Race.all()]

# ----------------------------------------------------------------------
# Subrace Registry
# Maps subrace key -> {"name": str, "parent": str, "bonuses": Dict[str, int]}
# These are D&D-style subraces not present in OG System base data.
# ----------------------------------------------------------------------
_subraces: Dict[str, Dict[str, Any]] = {}

def _register_subrace(key: str, name: str, parent: str, bonuses: Dict[str, int] = None):
    _subraces[key] = {
        "key": key,
        "name": name,
        "parent": parent,
        "bonuses": bonuses or {},
    }

# Populate standard D&D-style subraces for base races in OG System
_register_subrace("high_elf", "High Elf", "elf", {"INT": 1})
_register_subrace("wood_elf", "Wood Elf", "elf", {"WIS": 1})
_register_subrace("hill_dwarf", "Hill Dwarf", "dwarf", {"WIS": 1})
_register_subrace("mountain_dwarf", "Mountain Dwarf", "dwarf", {"STR": 2})
_register_subrace("lightfoot", "Lightfoot Halfling", "halfling", {"CHA": 1})
_register_subrace("strongheart", "Strongheart Halfling", "halfling", {"CON": 1})
_register_subrace("hub_goblin", "Hub Goblin", "goblin", {"CHA": 1})


def get_subraces_for_race(race_name: str) -> List[str]:
    """Return list of subrace keys for a given base race name or key."""
    race_key = race_name.lower()
    return [
        sr["name"]
        for sr in _subraces.values()
        if sr["parent"].lower() == race_key
    ]


def get_race_for_subrace(subrace_name: str) -> Optional[str]:
    """Return the parent race name for a given subrace name or key."""
    subrace_lower = subrace_name.lower()
    for sr in _subraces.values():
        if sr["name"].lower() == subrace_lower or sr["parent"].lower() == subrace_lower:
            return sr["parent"]
    return None


def get_subrace(subrace_name: str) -> Optional[Dict[str, Any]]:
    """Return subrace data dict by name or key, or None."""
    subrace_lower = subrace_name.lower()
    for sr in _subraces.values():
        if sr["name"].lower() == subrace_lower or sr["parent"].lower() == subrace_lower:
            return dict(sr)
    return None

def validate_subrace(subrace_name: str, race_name: str) -> bool:
    """Check that a subrace belongs to the given race."""
    parent = get_race_for_subrace(subrace_name)
    if parent is None:
        return False
    return parent.lower() == race_name.lower()

def get_class_list() -> List[str]:
    """Return list of class names"""
    return [c.name for c in OGClass.all()]

def get_skill_list() -> List[str]:
    """Return list of skill names"""
    return [s.name for s in Skill.all()]

def get_ability_score_list() -> List[str]:
    """Return list of attribute keys (brawn, finesse, wits, will)"""
    return [a.key for a in Attribute.all()]

def get_ability_score_full_names() -> List[str]:
    """Return list of attribute full names (Brawn, Finesse, Wits, Will)"""
    return [a.name for a in Attribute.all()]

def get_ability_score_lower_names() -> List[str]:
    """Return list of lowercase attribute names"""
    return [a.lower_name for a in Attribute.all()]

# ----------------------------------------------------------------------
# Backgrounds (hardcoded - OG System doesn't define these)
# ----------------------------------------------------------------------
BACKGROUNDS = [
    "Acolyte", "Charlatan", "Criminal", "Entertainer", "Folk Hero",
    "Gladiator", "Guild Artisan", "Hermit", "Knight", "Noble",
    "Outlander", "Pirate", "Sage", "Sailor", "Soldier", "Urchin",
    "Mercenary", "Spy", "Cultist", "Hermit", "Wanderer"
]

def get_background_list() -> List[str]:
    return BACKGROUNDS

# ----------------------------------------------------------------------
# Validation functions (same interface as dnd_data)
# ----------------------------------------------------------------------

def validate_race(race_name: str) -> bool:
    return Race.get(race_name) is not None

def validate_class(class_name: str) -> bool:
    return OGClass.get(class_name) is not None

def validate_skill(skill_name: str) -> bool:
    return Skill.get(skill_name) is not None

def validate_ability_score(score_name: str) -> bool:
    return Attribute.get(score_name) is not None

def validate_spell(spell_name: str) -> bool:
    """Check if spell exists in magic schools"""
    magic = _get_magic_data()
    schools = magic.get("magic", {}).get("schools", {})
    for school_data in schools.values():
        for effect in school_data.get("effects", []):
            if effect.get("name", "").lower() == spell_name.lower():
                return True
    return False

def validate_trait(trait_name: str) -> bool:
    return Trait.get(trait_name) is not None

def validate_proficiency(prof_name: str) -> bool:
    return validate_skill(prof_name)

# ----------------------------------------------------------------------
# Legacy compatibility functions
# ----------------------------------------------------------------------

def get_class_object(class_name: str) -> Optional[OGClass]:
    """Return class object for character creation"""
    return OGClass.get(class_name)

def get_class_description(class_name: str) -> str:
    """Get description of class"""
    cls = OGClass.get(class_name)
    if cls and cls.core_mechanic:
        return cls.core_mechanic.get("description", f"A {class_name} character.")
    return f"A {class_name} character."

def get_spellcasting_ability(class_name: str) -> Optional[str]:
    cls = OGClass.get(class_name)
    return cls.spellcasting_ability if cls else None

def get_spell_list() -> List[str]:
    """Return list of all spell effect names"""
    spells = []
    magic = _get_magic_data()
    schools = magic.get("magic", {}).get("schools", {})
    for school_data in schools.values():
        for effect in school_data.get("effects", []):
            spells.append(effect.get("name", ""))
    return spells

def get_spell_description(spell_name: str) -> str:
    """Get description of a spell"""
    magic = _get_magic_data()
    schools = magic.get("magic", {}).get("schools", {})
    for school_data in schools.values():
        for effect in school_data.get("effects", []):
            if effect.get("name", "").lower() == spell_name.lower():
                return effect.get("description", "No description available.")
    return "No description available."

# ----------------------------------------------------------------------
# Semantic matching (fuzzy + exact)
# ----------------------------------------------------------------------

def _fuzzy_match(raw: str, candidate: str, threshold: float = 0.7) -> float:
    """Return a similarity score between raw and candidate (0.0–1.0).

    Uses a multi-signal approach:
      1. SequenceMatcher ratio (character-level similarity)
      2. Token/word overlap (handles typos where words are still recognizable)
      3. Substring check (handles partial input)
    """
    raw_lower = raw.lower().strip()
    cand_lower = candidate.lower().strip()

    # 1. Exact match (score 1.0)
    if raw_lower == cand_lower:
        return 1.0

    # 2. SequenceMatcher character-level ratio
    seq_ratio = difflib.SequenceMatcher(None, raw_lower, cand_lower).ratio()

    # 3. Token/word overlap — how many input words appear in the candidate
    raw_words = set(raw_lower.split())
    cand_words = set(cand_lower.split())
    if raw_words and cand_words:
        overlap = len(raw_words & cand_words) / len(raw_words)
    else:
        overlap = 0.0

    # 4. Substring — candidate contains raw (or vice versa)
    is_substring = raw_lower in cand_lower or cand_lower in raw_lower

    # Weighted composite score
    score = 0.45 * seq_ratio + 0.35 * overlap + 0.20 * (1.0 if is_substring else 0.0)
    return round(score, 4)


def semantic_match(raw: str, category: str, names: List[str], threshold: float = 0.7) -> Optional[str]:
    """Match *raw* against *names* using exact + fuzzy matching.

    Returns the best canonical name if the score >= *threshold*, else None.
    """
    raw_lower = raw.lower().strip()
    best_name: Optional[str] = None
    best_score: float = 0.0

    for name in names:
        score = _fuzzy_match(raw, name, threshold)
        if score > best_score:
            best_score = score
            best_name = name

    if best_score >= threshold and best_name is not None:
        return best_name
    return None

def semantic_match_spell(raw: str) -> Optional[str]:
    return semantic_match(raw, "spells", get_spell_list())

def semantic_match_skill(raw: str) -> Optional[str]:
    return semantic_match(raw, "skills", get_skill_list())

def semantic_match_race(raw: str) -> Optional[str]:
    return semantic_match(raw, "races", get_race_list())

def semantic_match_subrace(raw: str) -> Optional[str]:
    """Match a subrace name or key against the registry."""
    raw_lower = raw.lower().strip().replace(" ", "_").replace("-", "_")
    for sr in _subraces.values():
        if sr["name"].lower() == raw_lower:
            return sr["name"]
        if sr["key"].lower() == raw_lower:
            return sr["name"]
    return None

def semantic_match_class(raw: str) -> Optional[str]:
    return semantic_match(raw, "classes", get_class_list())

def semantic_match_trait(raw: str) -> Optional[str]:
    return semantic_match(raw, "traits", [t.name for t in Trait.all()])

def semantic_match_proficiency(raw: str) -> Optional[str]:
    return semantic_match_skill(raw)

def semantic_match_ability_score(raw: str) -> Optional[str]:
    return semantic_match(raw, "attributes", get_ability_score_full_names())

def semantic_match_fighting_style(raw: str, class_name: str = None) -> Optional[str]:
    return None  # No fighting styles

# ----------------------------------------------------------------------
# Initialization check
# ----------------------------------------------------------------------
def verify_data():
    """Force load all data and log counts."""
    races = Race.all()
    classes = OGClass.all()
    skills = Skill.all()
    attrs = Attribute.all()
    logger.info(f"Loaded {len(races)} races from OG System.")
    logger.info(f"Loaded {len(classes)} classes from OG System.")
    logger.info(f"Loaded {len(skills)} skills from OG System.")
    logger.info(f"Loaded {len(attrs)} attributes from OG System.")
    logger.info(f"Attributes: {[a.name for a in attrs]}")

if __name__ == "__main__":
    print(f"Looking for og_system at: {OG_SYSTEM_DIR}")
    print(f"Exists? {OG_SYSTEM_DIR.exists()}")
    verify_data()   # this loads JSON and logs counts
