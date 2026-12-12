# Visual Asset System Design

## Overview

This document defines the visual asset system for dj2, providing persistent visual representation for characters, locations, and game objects while maintaining the deterministic simulation framework.

## Core Principles

### 1. Simulation Truth is Authoritative
- WorldState and EventLog determine what exists and what has happened
- Visual assets are presentation-only, never affect game state
- AI models interpret and render supplied information; they do not invent authoritative changes

### 2. Phased Approach
- **Phase 1: Character Creation** - Rich 2D visuals with immediate feedback
- **Phase 2: Major Game Mechanics** - Core systems established, visual representation becomes important
- **Phase 3: 3D Enhancement** - Optional 3D models for important scenes

### 3. Pre-Generation Library Strategy
- Generate assets during character creation, not during gameplay
- Component-based approach with common decorative items
- Overlay system for damage, effects, and conditions
- Eliminates VRAM conflicts with main AI model

## Architecture

### Visual Identity and Epochs

Each character or significant visual entity has a persistent identity definition:

```yaml
character: tharic
identity:
  physical_appearance: "tall, lean human male with sharp features"
  distinguishing_features: "scar across left eyebrow"
  body_proportions: "athletic build"
  hair: "black, kept short"
  face: "angular, stern expression"
  complexion: "weathered tan"
  clothing: "leather armor with fur trim"
  weapons: "longsword and dagger"
  artistic_style: "realistic fantasy"
  reference_images:
    - portrait_front.png
    - portrait_side.png
    - full_body.png
  current_epoch: 2
  asset_revisions:
    epoch_001: "initial character creation"
    epoch_002: "acquired enchanted armor"
```

### Visual Change Manifest

The deterministic system produces change manifests describing differences between existing visual representation and current authoritative game state:

```yaml
character: tharic
base_epoch: 2
changes:
  - type: equipment_damage
    item: steel_chestplate
    condition: dented
  - type: equipment_acquired
    item: enchanted_axe
    appearance: dark_steel_with_blue_runes
  - type: temporary_effect
    effect: blood_on_left_sleeve
render_requests:
  - updated_portrait
  - equipment_detail
epoch_change: false
```

## Implementation Strategy

### Phase 1: Character Creation (2D Foundation)

#### Template-Based Generation
- Base templates for each race/body type
- Clothing/armor templates that fit the base
- Weapon templates with different conditions/levels
- Overlay system for damage, effects, conditions

#### User Customization Flow
1. User selects race/body type → System loads base template
2. User chooses clothing/armor → System applies clothing template
3. User selects weapons → System applies weapon templates
4. User customizes features → AI fills in details within template constraints
5. System generates all variations → Damage overlays, condition effects, etc.

### Phase 2: Spine 2D Animation Integration

#### Combat Animations by Weapon Type
```python
weapon_animations = {
    'sword': {
        'attack_slash': 'sword_slash_animation.spine',
        'attack_thrust': 'sword_thrust_animation.spine',
        'attack_downward': 'sword_downward_animation.spine',
        'block': 'sword_block_animation.spine',
        'parry': 'sword_parry_animation.spine'
    },
    'axe': {
        'attack_chop': 'axe_chop_animation.spine',
        'attack_sweep': 'axe_sweep_animation.spine',
        'attack_overhead': 'axe_overhead_animation.spine',
        'block': 'axe_block_animation.spine'
    },
    'bow': {
        'attack_draw': 'bow_draw_animation.spine',
        'attack_release': 'bow_release_animation.spine',
        'reload': 'bow_reload_animation.spine'
    }
}
```

#### Spell Casting Animations by School
```python
spell_animations = {
    'evocation': {
        'fire_bolt': 'fire_bolt_animation.spine',
        'lightning_bolt': 'lightning_bolt_animation.spine',
        'fireball': 'fireball_animation.spine',
        'cone_of_cold': 'cone_of_cold_animation.spine'
    },
    'abjuration': {
        'shield': 'shield_animation.spine',
        'counterspell': 'counterspell_animation.spine',
        'dispel_magic': 'dispel_magic_animation.spine'
    }
}
```

#### Special Animations
- **Idle animations with weapons**: twirling, spinning, fidgeting
- **Failure animations**: flipping/twirling knife then dropping it
- **Spell failures**: general "pffft" effects, backfire effects

### Phase 3: 3D Enhancement (Optional)

#### GET3D Integration
- Generate 3D models from 2D reference images during character creation
- Auto-rigging for animation capabilities
- FBX export for game engine compatibility
- Fallback to 2D when 3D resources unavailable

## Integration with dj2 Systems

### Character System Integration
- Visual assets linked to Character entities in WorldState
- Appearance changes triggered by equipment, damage, and condition events
- Persistent identity across sessions and epochs

### Event System Integration
- Visual updates driven by EventLog events
- Change manifests derived from authoritative state changes
- Rendering tasks queued based on significant events

### Resource Management
- 2D assets: always available, low resource usage
- 3D assets: generated during character creation, used selectively
- VRAM management: 3D rendering only when beneficial

## File Structure

```
visual_assets/
  characters/
    tharic/
      identity.yaml
      epoch_001/
        references/
        portraits/
        equipment/
      epoch_002/
        references/
        portraits/
        equipment/
      current
  locations/
    templates/
      environments/
      structures/
      weather/
      time_of_day/
  components/
    exterior/
    interior/
    decorative/
  animations/
    combat/
    spells/
    movement/
    conditions/
```

## Benefits

1. **Immediate User Experience** - Rich visuals during character creation
2. **Resource Efficiency** - Pre-generated assets, no runtime generation delays
3. **Consistent Quality** - Controlled art direction across all assets
4. **Deterministic Orchestration** - Rendering controlled by game state, not AI invention
5. **Future-Proof Design** - Gradual enhancement path from 2D to 3D

## Next Steps

1. Implement basic template system for character creation
2. Integrate Spine 2D animation library
3. Add overlay system for damage and effects
4. Create component-based location system
5. Add optional 3D enhancement pipeline
