# Animation System Design (Spine 2D)

## Overview

Spine 2D provides flash-type animations for the dj2 visual asset system. Animations are pre-generated during character creation and available instantly during gameplay — no runtime generation, no VRAM conflicts with the main AI model.

## Animation Categories

### 1. Combat Animations by Weapon Type

All weapon animations reference the wielded weapon's visual template. Attack types map to the D&D combat baseline: melee uses STR-based attacks, ranged uses DEX-based attacks.

| Weapon | Animations |
|--------|-----------|
| Sword | slash, thrust, downward chop, block, parry |
| Axe | chop, sweep, overhead, block |
| Bow | draw, release, reload |
| Staff | melee bash, spell channel |
| Dagger | stab, slash, throw |
| Mace/Flail | smash, swing |
| Spear/Pike | thrust, sweep |
| Unarmed | punch, kick, grapple |

### 2. Spell Casting Animations by School

Each spell school gets a casting animation template. Individual spells reuse the school template with particle/effect overlays.

| School | Animations |
|--------|-----------|
| Evocation | fire_bolt, lightning_bolt, fireball, cone_of_cold |
| Abjuration | shield, counterspell, dispel_magic |
| Conjuration | summon_creature, gate, dimension_door |
| Divination | detect_magic, clairvoyance, true_seeing |
| Enchantment | charm_person, dominate, sleep |
| Illusion | silent_image, major_image |
| Necromancy | chill_touch, animate_dead |
| Transmutation | polymorph, stone_shape |

### 3. Idle Animations with Weapons

Characters holding weapons should have personality-driven idle animations:

- **Sword**: twirl on finger, test the edge, resting point
- **Axe**: heft on shoulder, scrape blade on palm
- **Bow**: check string, adjust grip
- **Dagger**: flip and catch, spin on finger
- **Staff**: tap rhythmically, lean on it

These loop during rest, conversation, and between combat rounds. They make characters feel alive without costing gameplay time.

### 4. Failure Animations

When actions fail (attack misses, spell fizzles, skill check fails):

#### Weapon Failures
- **Dagger**: flip attempt → drop → weapon falls to ground with clatter
- **Sword**: fumble the swing → stumble → recover
- **Bow**: arrow slips from hand → quick reload
- **General**: fumble animation template per weapon category

#### Spell Failures (tiered, not per-spell)
Three generic failure effects shared across all spell schools:

| Tier | Effect | Use When |
|------|--------|----------|
| Small | "pffft" — brief sputter, wispy smoke | Minor fizzle, low-level slot wasted |
| Medium | "pop" — spark burst, brief flash | Moderate failure, spell partially works |
| Large | "backfire" — energy surge, wild effect | Critical failure, unleashed power hits unintended target |

The backfire tier should show an unintended effect (wrong direction, wrong target, self-affect) driven by the deterministic adjudication result — the animation is presentation, the outcome comes from EventLog.

#### Backfire Effect Library
- **Wild magic surge**: chaotic energy burst
- **Directional error**: spell goes wrong way
- **Target swap**: hits nearest entity instead of intended
- **Self-affect**: caster catches their own spell
- **Partial manifest**: spell half-works with side effect

### 5. Movement Animations

| Category | Animations |
|----------|-----------|
| Locomotion | walk, run, sprint, crawl, climb, swim |
| Rest | sit, sleep, meditate |
| Interaction | talk, gesture, emote, dance |

### 6. Condition and Status Animations

Driven by game state changes from EventLog:

- **Damage overlays**: scratched, bleeding, broken_bone, poisoned
- **Environmental**: muddy, bloodied, dusty, smoky
- **Magical**: glowing, crackling, aura, corrupted
- **Status**: stunned, poisoned, blessed, cursed, frightened

These are overlay animations applied on top of the base character skeleton — they don't replace the character's appearance, they layer on it.

## Integration with dj2

### Character Creation Phase
1. User selects race, class, weapons, equipment
2. System loads matching animation templates
3. Pre-generates all animation variants for selected equipment
4. Stores in `visual_assets/animations/` alongside character identity

### Gameplay Phase
1. EventLog emits action events (attack, spell, skill check)
2. Deterministic adjudication produces outcome (hit/miss/fail/backfire)
3. Animation system selects matching animation from pre-generated library
4. Animation plays as presentation layer — does not affect game state

### Authority Boundary
- **EventLog**: what happened (authoritative)
- **Adjudication**: outcome (authoritative)
- **Animation**: how it looks (presentation only)
- **AI narration**: describes it (presentation only)

Animation never determines outcomes. A backfire animation plays *because* the adjudication engine produced a backfire result — not the other way around.

## File Structure

```
visual_assets/
  animations/
    combat/
      sword/
        attack_slash.spine
        attack_thrust.spine
        block.spine
        parry.spine
        idle_twirl.spine
        fumble.spine
      axe/
        ...
    spells/
      evocation/
        cast.spine
        fire_bolt.spine
        failure_small.spine
        failure_medium.spine
        failure_backfire.spine
    movement/
      walk.spine
      run.spine
      sit.spine
    conditions/
      bleeding.spine
      poisoned.spine
      blessed.spine
```

## Framework Choice: Spine 2D

Selected over alternatives (DragonBones, Pixi.js alone, Phaser, Rive) because:
- Works with existing 2D asset pipeline — no format changes needed
- Skeletal animation maps cleanly to the component/overlay system
- Pre-generated animation library fits the VRAM-constrained workflow
- Industry standard tooling for 2D game animation
- Lightweight runtime suitable for the 8 GB card environment
