# Location Visual System Design

## Overview

Locations use a modular component approach: pre-generated exterior, interior, and decorative pieces combined at runtime based on authoritative game state. No runtime generation delay — components are assembled instantly from the library.

## Core Idea

Rather than generating a full location image for every scene, the system stores individual components (walls, doors, furniture, lighting, decorations) as separate visual assets. The renderer composes them based on what the game state says the location looks like. This gives a rich array of looks from a bounded library.

When something genuinely new appears (a wonder, a unique discovery), the system generates it once, adds rich lore, and integrates it into the library with the same lifecycle variations as existing items.

## Component Categories

### Exterior Components

| Category | Variations |
|----------|-----------|
| Walls | stone, wood, thatch, mixed materials |
| Doors | wooden, reinforced, magical, ornate |
| Windows | small, large, stained glass, barred |
| Roofs | pitched, flat, domed, multi-level |
| Ground | dirt, cobblestone, grass, snow, mud |
| Vegetation | bare, sparse trees, dense forest, garden |

### Interior Components

| Category | Variations |
|----------|-----------|
| Flooring | stone, wood, tile, carpet, dirt |
| Walls (interior) | plastered, exposed stone, wood paneling, tapestries |
| Ceiling | exposed beams, vaulted, flat, domed |
| Lighting | candles, torches, lamps, chandeliers, magical light |
| Furniture | tables, chairs, beds, storage, workstations |

### Common Decorative Items

Shared across interior and exterior — these are the pieces that give locations character:

| Category | Items |
|----------|-------|
| Wall decor | paintings, tapestries, mirrors, mounted shields, weapon racks |
| Floor items | rugs, carpets, mats |
| Lighting | candles, lanterns, torches, chandeliers |
| Storage | chests, barrels, crates, cabinets |
| Workstations | workbenches, alchemy tables, forge equipment, writing desks |
| Utilities | fireplaces, stoves, wells, staircases |

### Style Templates

Styles control the palette and material choices across all components:

| Style | Materials | Mood |
|-------|-----------|------|
| Medieval European | stone, oak, iron, thatch | grounded, historic |
| Fantasy Exotic | ornate wood, colored glass, metal accents | wondrous, otherworldly |
| Eastern-Inspired | bamboo, silk, curved roofs, paper screens | serene, refined |
| Dwarven | cut stone, metal, geometric patterns | solid, ancient |
| Elven | living wood, flowing lines, natural integration | graceful, timeless |
| Dungeon Ancient | weathered stone, ruins, moss, mystery | dangerous, forgotten |
| Corrupted | darkened materials, cracked stone, unnatural glow | wrong, unsettling |

A style template selects which material variant of each component to use. A "Dwarven great hall" is the same structural components as a "Medieval great hall" but with stone-and-metal materials instead of oak-and-thatch.

## Location States

Each location has a state derived from WorldState and EventLog:

| Dimension | Values |
|-----------|--------|
| Condition | pristine, worn, damaged, ruined |
| Occupancy | abandoned, inhabited, bustling |
| Development | newly built, established, aged, historical |
| Weather | clear, rainy, snowy, foggy, stormy |
| Time of day | dawn, morning, noon, afternoon, dusk, night |
| Special effects | none, magical, corrupted, blessed |

The renderer selects component variants that match the current state. A "damaged, abandoned, weathered" tavern uses cracked plaster, broken furniture, dust overlays, and dim lighting — all pre-generated pieces, instantly assembled.

## Change Manifests for Locations

Same pattern as characters — the deterministic system produces a manifest describing what changed:

```yaml
location: the_prancing_pony_tavern
changes:
  - type: structural_damage
    element: front_door
    condition: kicked_in
  - type: decoration_added
    item: bounty_board
    source: quest_posted
  - type: occupancy_change
    from: abandoned
    to: inhabited
    cause: new_innkeeper_arrived
render_requests:
  - updated_exterior
epoch_change: false
```

## Exception Handling: New Wonders

When the game state introduces something not in the library (a unique magical artifact, a newly discovered location type, a world-shaking event):

1. **Flag the gap** — change manifest identifies a component not in the library
2. **Generate once** — create the new component with appropriate style matching
3. **Add lore** — attach a description, history, and significance to the asset record
4. **Integrate** — add to the library with the same lifecycle variations (pristine → worn → damaged → ruined)
5. **Future use** — the component is now available for all subsequent scenes

This means the library grows over the campaign. Early sessions use the base templates; later sessions have a richer, campaign-specific library that reflects everything that happened.

## Integration with dj2

### Authority Boundary
- **WorldState**: what the location is (authoritative)
- **EventLog**: what happened to it (authoritative)
- **Change manifest**: derived from state diff (deterministic)
- **Visual assembly**: presentation only, never affects game state

### Event-Driven Updates
- Location events (construction, damage, discovery, weather) trigger manifest generation
- Manifest drives component reassembly
- Only changed components are re-rendered — unaffected pieces stay the same

### Pause Points
Visual assembly happens at suitable pause points in the simulation:
1. Reach a consistent snapshot
2. Generate change manifests for affected locations
3. Assemble visuals from component library
4. Resume simulation from unchanged authoritative state

## File Structure

```
visual_assets/
  locations/
    components/
      exterior/
        walls/
          stone/
          wood/
          thatch/
        doors/
          wooden/
          reinforced/
          magical/
        windows/
          small/
          large/
          stained_glass/
      interior/
        flooring/
        wall_treatments/
        furniture/
        lighting/
      decorative/
        wall_decor/
        floor_items/
        storage/
        workstations/
    styles/
      medieval_european.yaml
      fantasy_exotic.yaml
      dwarven.yaml
      elven.yaml
      dungeon_ancient.yaml
    states/
      condition/
      weather/
      time_of_day/
```
