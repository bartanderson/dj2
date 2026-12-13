# Play Loop Simulation Plan - Harden Infrastructure Through Realistic Scenarios

## Goal
Exercise all systems in realistic play scenarios to find weaknesses, harden infrastructure, and validate the gameplay loop before going further.

## Strategy: Close to Actual Play Loop

Instead of full integration (5-8 hours), we'll create a **play loop simulation** that:
1. Uses the actual systems (combat, action resolver, characters)
2. Simulates realistic game scenarios
3. Exercises the event flow and escalation
4. Finds weaknesses through actual play
5. Can be re-run quickly to test changes

## What We'll Build

### Phase 1: Play Loop Simulator (2-3 hours)
**Goal**: Create a simulator that runs realistic game scenarios

1. **Create Play Loop Simulator** (`tools/play_loop_simulator.py`)
   - Define party characters with full stats and equipment
   - Define encounter sequence (combat, skill challenges, social)
   - Assign decisions/actions for each encounter
   - Run through the actual game systems
   - Track outcomes and events

2. **Create Realistic Scenarios**
   - Scenario 1: Combat encounter (party vs monsters)
   - Scenario 2: Skill challenge (athletics, perception, persuasion)
   - Scenario 3: Social encounter (negotiation, intimidation)
   - Scenario 4: Exploration (travel, discovery, traps)
   - Scenario 5: Mixed encounter (combat + skill checks + social)

3. **Exercise Event Flow**
   - Verify events are emitted correctly
   - Verify escalation engine processes events
   - Verify consequences propagate
   - Track event chains

### Phase 2: Weakness Analysis (1 hour)
**Goal**: Identify weaknesses from simulation results

1. **Analyze Simulation Results**
   - Check for missing events
   - Check for incorrect outcomes
   - Check for balance issues
   - Check for integration gaps

2. **Identify Hardening Needs**
   - What breaks?
   - What's missing?
   - What's fragile?
   - What needs testing?

### Phase 3: Hardening (1-2 hours)
**Goal**: Fix weaknesses found in simulation

1. **Fix Critical Issues**
   - Wire missing integrations
   - Fix broken event flow
   - Add missing validation
   - Improve error handling

2. **Add Hardening Tests**
   - Create tests for discovered weaknesses
   - Add regression tests
   - Add integration tests

### Phase 4: Re-Test (30 minutes)
**Goal**: Validate fixes with re-run simulation

1. **Re-run Simulation**
   - Verify fixes work
   - Check for regressions
   - Validate improvements

2. **Iterate if Needed**
   - Find new weaknesses
   - Fix and re-test
   - Continue until stable

## Why This Approach

### Pros
- ✅ Fast (3-5 hours vs 5-8 hours)
- ✅ Tests actual systems, not mocks
- ✅ Finds real weaknesses through play
- ✅ Can iterate quickly
- ✅ Produces actionable results
- ✅ Hardens infrastructure before going further

### Cons
- ⚠️ Not full integration (but tests the same systems)
- ⚠️ May not catch all integration issues
- ⚠️ Requires fixing issues as we find them

## What Makes This Close to Actual Play Loop

1. **Uses Actual Systems**
   - Real Character objects with full stats
   - Real combat system with actual mechanics
   - Real action resolver with actual checks
   - Real event log and escalation

2. **Realistic Scenarios**
   - Real party compositions (fighter, wizard, rogue, cleric)
   - Real equipment and resources
   - Real encounter sequences
   - Real decision-making

3. **Real Event Flow**
   - Events emitted by actual systems
   - Events processed by escalation engine
   - Consequences propagated
   - Event chains tracked

4. **Real Outcomes**
   - Actual combat resolution
   - Actual skill checks
   - Actual victory/defeat
   - Actual resource consumption

## Example Simulation Scenario

```python
# Define party
party = [
    Character("Thorin", "Human", "Fighter", level=3, 
              abilities={"STR": 16, "DEX": 12, "CON": 15, "INT": 10, "WIS": 8, "CHA": 10},
              skill_proficiencies=["Athletics", "Intimidation"],
              save_proficiencies=["STR", "CON"]),
    
    Character("Elara", "Half-Elf", "Wizard", level=3,
              abilities={"STR": 8, "DEX": 14, "CON": 12, "INT": 17, "WIS": 12, "CHA": 14},
              skill_proficiencies=["Arcana", "History", "Investigation"],
              save_proficiencies=["INT", "WIS"]),
    
    Character("Shadow", "Halfling", "Rogue", level=3,
              abilities={"STR": 10, "DEX": 18, "CON": 13, "INT": 14, "WIS": 11, "CHA": 15},
              skill_proficiencies=["Stealth", "Deception", "Sleight of Hand"],
              save_proficiencies=["DEX", "INT"]),
]

# Define encounter sequence
encounters = [
    {
        "type": "combat",
        "description": "Ambushed by goblins on the road",
        "monsters": ["goblin_scout", "goblin_scout", "goblin_warrior"],
        "decisions": ["fight", "attack", "attack", "attack"]
    },
    {
        "type": "skill_challenge",
        "description": "Navigate the swamp to avoid the lair",
        "checks": [
            {"skill": "Survival", "dc": 14, "character": "Thorin"},
            {"skill": "Perception", "dc": 12, "character": "Elara"},
            {"skill": "Acrobatics", "dc": 15, "character": "Shadow"}
        ],
        "decisions": ["attempt", "attempt", "attempt"]
    },
    {
        "type": "social",
        "description": "Negotiate with the village elder for information",
        "checks": [
            {"skill": "Persuasion", "dc": 13, "character": "Elara"},
            {"skill": "Insight", "dc": 12, "character": "Shadow"}
        ],
        "decisions": ["persuade", "insight"]
    }
]

# Run simulation
result = run_play_loop_simulation(party, encounters)
```

## Deliverables

1. **Play Loop Simulator** (`tools/play_loop_simulator.py`)
   - Runs realistic scenarios
   - Uses actual game systems
   - Tracks outcomes and events

2. **Test Scenarios** (`tools/test_play_loop_scenarios.py`)
   - Combat scenarios
   - Skill challenge scenarios
   - Social encounter scenarios
   - Exploration scenarios
   - Mixed scenarios

3. **Weakness Analysis** (`docs/play_loop_weakness_analysis.md`)
   - Issues found
   - Weaknesses identified
   - Hardening recommendations

4. **Hardening Fixes** (code changes)
   - Fix critical issues
   - Add missing integrations
   - Improve error handling

5. **Re-Test Results** (simulation output)
   - Validated fixes
   - Improved stability
   - Ready for next phase

## Timeline

- **Phase 1**: 2-3 hours (build simulator + scenarios)
- **Phase 2**: 1 hour (analyze weaknesses)
- **Phase 3**: 1-2 hours (harden infrastructure)
- **Phase 4**: 30 minutes (re-test)

**Total**: 4-6 hours

## Success Criteria

1. ✅ Simulator runs realistic scenarios
2. ✅ All systems exercised (combat, actions, events)
3. ✅ Weaknesses identified and documented
4. ✅ Critical issues fixed
5. ✅ Re-test validates fixes
6. ✅ Infrastructure hardened
7. ✅ Ready for next phase (full integration or more scenarios)

## Next Steps

If you agree with this approach, I would:

1. **Create Play Loop Simulator** (~1 hour)
   - Build the simulator framework
   - Integrate actual game systems
   - Create event tracking

2. **Create Test Scenarios** (~1 hour)
   - Define party characters
   - Define encounter sequences
   - Assign decisions/actions

3. **Run First Simulation** (~30 minutes)
   - Execute scenarios
   - Collect results
   - Identify issues

4. **Analyze Weaknesses** (~1 hour)
   - Review simulation results
   - Identify patterns
   - Document issues

5. **Harden Infrastructure** (~1-2 hours)
   - Fix critical issues
   - Add missing integrations
   - Improve error handling

6. **Re-Test** (~30 minutes)
   - Re-run simulation
   - Validate fixes
   - Iterate if needed

**Total**: 4-6 hours

## Questions for You

1. **Does this approach make sense?** (Close to play loop, fast iteration, harden through play)
2. **What scenarios do you want to prioritize?** (Combat, skill challenges, social, exploration, mixed)
3. **Do you want to start with a specific scenario or build all at once?**
4. **What's your success criteria?** (What does "hardened" mean to you?)

Let me know and I'll proceed!