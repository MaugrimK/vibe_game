# Vibe Game - Codebase Summary

**Last Updated:** 2025-01-22
**Purpose:** Quick reference for Claude Code to understand repository structure without reading all files.

---

## PROJECT OVERVIEW

Vibe Game is a turn-based strategy game inspired by similar strategy games. Features include:
- Pygame-ce dimetric isometric UI (4,498 LOC) **- Now uses unified game interface**
- Unified game interface layer for UI independence
- Turn-based economy and combat systems
- Company-based military units (up to 6 units per company)
- Settlement building with resource production
- Zone mechanics (ZoC, ZoS for healing, ZoP)
- AI opponent system
- Comprehensive event logging

**SIMPLIFIED UNIT SYSTEM:** Currently only uses **swordsman** as the single unit type. All references to other unit types (militia, knight, captain, archers, cavalry, support units) have been removed from production code and data files.

**NOTE:** Hero functionality has been removed from the codebase. Zone of Supply (ZoS) is now only used for healing companies.

**COMBAT SYSTEM:** Uses **unit-based 1v1 combat** where individual units select and fight enemy targets. Each unit attacks its assigned target until it dies, then selects a new target. Multiple units can gang up on one target. All damage is applied simultaneously each round. Combat ends only when one side has zero living units.

**Tech Stack:** Python 3.12+, pygame-ce 2.5+, pydantic 2.0+, pytest, mypy, ruff, uv

---

## DIRECTORY STRUCTURE

```
vibe_game/
├── data/                    # YAML game data (units, components, maps, rules)
├── src/vibe_game/           # Main game package
│   ├── interface/          # Unified game interface (NEW: 3 modules)
│   ├── pygame_ui/          # Graphical interface (18 modules, 4498 LOC)
│   ├── economy/            # Resources, factions, production
│   ├── units/              # Units, companies, heroes
│   ├── settlements/        # Settlements and building components
│   ├── combat/             # Combat resolution and damage
│   ├── zones/              # Zone mechanics (ZoC/ZoS/ZoP)
│   ├── map/                # Tile-based map system
│   ├── game_loop/          # Game state and action logging
│   ├── config/             # YAML configuration loading
│   ├── ai/                 # AI decision-making
│   └── exceptions.py       # Custom exception hierarchy
└── tests/                  # Pytest test suite
    ├── interface/          # Interface layer tests (NEW: 21 tests)
    └── ...
```

---

## DATA FILES (data/)

**Read these YAML files directly when needed. Summaries below for quick reference:**

**data/game_rules.yaml** - Global game mechanics (economy, settlements, zones, combat, hero, AI thresholds)

**data/company_templates.yaml** - Pre-configured company compositions (Swordsman only)

**data/units/** - Unit type definitions with stats and upkeep costs:
- infantry.yaml (swordsman only - wood: 2, iron: 2 upkeep)

**data/components/** - Settlement building definitions:
- economy.yaml (market increases gold, mine increases stone, lumber mill increases wood, forge increases iron)
- military.yaml (barracks)
- support.yaml (empty placeholder)

**data/maps/default_map.yaml** - 50x50 map with terrain, resource nodes, starting positions

---

## SOURCE CODE (src/hero/)

### Package: pygame_ui/ (18 modules, 4,498 LOC)

**Graphical interface with dimetric isometric projection. Now uses GameInterface layer for all game logic.**

**Core:**
- interface.py - Main controller, creates GameInterface, event loop, coordinates rendering (screen sizes: 1400x900 or 2200x1200)
  - Uses `game_interface.end_turn()` for turn processing
  - Uses `game_interface.get_dual_faction_stats()` for faction data
  - Uses `game_interface.get_new_logs()` for incremental log updates
- camera.py - Viewport control, pan (WASD), zoom (0.5x-2.0x), screen↔world coordinate transformation
- map_renderer.py - Dimetric tile rendering (TILE_WIDTH=64, TILE_HEIGHT=32), viewport culling

**Selection & Interaction:**
- selection_manager.py - Tracks selected entity, click handling, ownership validation
- company_mover.py - Movement preview, validation
- company_selection_renderer.py, settlement_selection_renderer.py - Entity detail renderers

**Panels:**
- stats_panel.py - Dual-column faction comparison, accepts `FactionStats` dataclass from interface
- logs_panel.py - Event message display, receives `FormattedLogEntry` from interface
- selection_panel.py - Top-right entity info
- button_panel.py - Button grid container

**Components:**
- button.py - Base button class with states
- hire_company_button.py - Company recruitment interface
- building_button.py - Component building interface
- sprite_atlas.py - Sprite loading and caching
- zone_overlay_renderer.py - Zone visualization overlays

**Key Architecture:** UI layer only renders; all game logic accessed via interface/ package

---

### Package: economy/ (2 modules)

**resources.py** - `Resource` class (5 types: gold/wood/stone/iron/mana with stockpile, production_rate, consumption_rate), `Faction` class (owns resources, settlements, companies; has support_limit property)

**production.py** - `calculate_resource_shortfall()`, `update_economy()` (applies production, consumption, shortfall penalty: 1 gold per unit deficit)

**Key:** All resources (including gold) are zero-floored and cannot go negative

---

### Package: units/ (3 modules)

**unit.py** - `Unit` class with health, attack, defense, experience, upkeep; `from_config()` factory

**company.py** - `Company` class (1-6 units, position); Functions: `recruit_company()`, `move_company()`

**heroes.py** - `Hero` class with state machine (available/attached/dead/resurrecting), buffs, resurrection mechanics; Functions: `attach_hero()`, `detach_hero()`, `resurrect_hero()` **[NOT YET USED IN GAME]**

---

### Package: settlements/ (2 modules)

**settlement.py** - `Settlement` class (position, owner, upgrade_level 1-5, components); Properties scale with level: component_slots (2-6), zone_of_supply_radius (3-7), zone_of_population_radius (5-13); Functions: `build_settlement()` (500 gold), `upgrade_settlement()` (300 gold)

**components.py** - `Component` class (type, cost, production dict, support_contribution); `add_component()` validates slots, gold, no duplicates

---

### Package: combat/ (2 modules)

**combat.py** - `CombatEngagement` class (attacker, defender, round_number, status, statistics, combat_log, target_assignments); Functions: `trigger_combat()`, `resolve_combat_round()`, `finalize_combat()`, `check_settlement_capture()`

**damage.py** - `calculate_damage()` (base_damage * random_variance, min 1)

**Key Combat System (Unit-based 1v1):**
- Each unit randomly selects an enemy target (multiple units can gang up on one target)
- Units attack their assigned target until it dies, then select new target next round
- All damage calculated and applied simultaneously each round
- Combat ends only when one side has zero living units
- Target assignments tracked via `target_assignments` dict (maps unit id() to target id())

---

### Package: zones/ (1 module)

**zones.py** - `Zone` class (center, radius, zone_type: ZoC/ZoS/ZoP, owner_id); Functions: `calculate_zone()` (Euclidean distance, cached), `invalidate_zone_cache()`, `check_zone_overlap()`, `get_entities_in_zone()`

**Zone Types:** ZoC (combat), ZoS (hero attachment - NOT USED), ZoP (settlement spacing)

**Performance:** Global _zone_cache, spatial indexing grid (10x10 tiles) for O(n) overlap detection

---

### Package: map/ (2 modules)

**tile.py** - `Tile` class (x, y, terrain_type, passable, resource_node, occupant)

**map.py** - `Map` class (width, height, tiles[x][y], resource_nodes dict); Functions: `get_tile()`, `calculate_distance()` (Euclidean)

**Key:** Water blocks movement, one entity per tile

---

### Package: game_loop/ (2 modules)

**game_state.py** - `GameState` class (tick_count, tick_mode, seed, factions, map, active_combats, rng, turn_events, action_log); Functions: `initialize_game()` (2 factions, empty 50x50 map, 1000 gold), `create_test_scenario()` (loads default_map.yaml, starting settlements/companies)

**action_log.py** - `ActionLog` class (events list, max 1000); `LogEvent` class (event_type: recruit/build/upgrade/move/combat_initiated/combat_progress/combat_concluded/turn_end, actor, turn, details); Methods: `log_event()`, `get_recent()`, `get_turn_events()`

**Key:** Seeded RNG for deterministic replays, ActionLog for UI/analytics

---

### Package: interface/ (3 modules)

**Unified game interface layer that decouples UI implementations from game model logic. Pygame UI now uses this exclusively; available for CLI, web, and tests.**

**game_interface.py** - `GameInterface` class - Main API with commands (modify state) and queries (read state):
- Commands: `end_turn()`, `build_component()`, `upgrade_settlement()`, `recruit_company()`, `move_company_to()` - All return `CommandResult` with success/failure
- Queries: `get_faction_stats()`, `get_dual_faction_stats()`, `get_logs()`, `get_new_logs()`, `get_selection_info()`, `get_available_buildings()`, `get_available_templates()`, `get_map_state()`
- Helpers: `_find_faction()`, `_find_settlement()`, `_find_company()`

**data_types.py** - Dataclass definitions for interface responses: `FactionStats`, `ResourceInfo`, `CompanyInfo`, `SettlementInfo`, `UnitInfo`, `FormattedLogEntry`, `CompanyDisplayInfo`, `SettlementDisplayInfo`, `AvailableBuilding`, `CompanyTemplate`, `CommandResult`, `MapState`

**formatters.py** - `Formatters` class - Internal formatting helpers used by GameInterface:
- `format_faction_stats()` - Converts Faction → FactionStats
- `format_log_events()` - Converts LogEvent list → FormattedLogEntry list with color/formatting
- `format_company_info()` - Converts Company → CompanyDisplayInfo
- `format_settlement_info()` - Converts Settlement → SettlementDisplayInfo

**Key Benefits:**
- Complete game logic testable without pygame (19 tests, 0 pygame imports)
- **Pygame UI fully migrated** - uses interface for all game operations
- Same interface available for CLI, web, or other UIs
- Clear separation: UI only renders, interface handles logic
- Strongly-typed API with dataclasses

**Integration with Pygame UI:**
- `PygameInterface` creates `GameInterface(game_state)` on initialization
- All button handlers use interface commands (e.g., `game_interface.end_turn()`)
- `StatsPanel.render()` accepts `FactionStats` from `get_dual_faction_stats()`
- `LogsPanel` receives `FormattedLogEntry` list from `get_new_logs()`
- Zero direct game model access in UI rendering code

---

### Package: config/ (1 module)

**loader.py** - Pydantic models for YAML validation: `UnitConfig`, `ComponentConfig`, `MapConfig`, `EconomyRulesConfig`, `CombatRulesConfig`, `ZoneRulesConfig`, `SettlementRulesConfig`, `HeroRulesConfig`, `AIRulesConfig`; Functions: `load_all_units()`, `load_map_from_yaml()`, `load_game_rules()`

---

### Package: ai/ (1 module)

**ai_player.py** - Action dataclasses: `BuildComponentAction`, `BuildSettlementAction`, `RecruitCompanyAction`, `MoveCompanyAction`; Functions: `needs_economy_boost()` (gold<500), `should_expand()` (gold>1500, no enemies within 15 tiles)

**Constants:** ECONOMY_BOOST_THRESHOLD=500, EXPANSION_GOLD_THRESHOLD=1500, MILITARY_BUFFER=1, ATTACK_STRENGTH_RATIO=1.2

**Key:** Priority: Economy → Expansion → Military; AI recruits swordsman companies

---

### Root Package Files

**exceptions.py** - Exception hierarchy: `GameError` (base), `InsufficientResourcesError`, `InvalidPositionError`, `InvalidStateError`, `ConfigurationError`, `SupportLimitExceededError`

**__main__.py** - Entry point: `python -m vibe_game` launches PygameInterface with test scenario

---

## ARCHITECTURE

**Data Hierarchy:** GameState → Factions → (Resources, Settlements→Components, Companies→Units, Hero Pool), Map→Tiles, Active Combats, ActionLog

**Key Patterns:**
- **Layered Architecture**: Model (game entities) → Interface (GameInterface) → View (pygame_ui)
  - UI never accesses model directly; all operations go through GameInterface
  - Commands modify state (end_turn, build, recruit, move)
  - Queries return formatted dataclasses (FactionStats, FormattedLogEntry, etc.)
- Entity-Component: Companies contain 1-6 units; Components in Settlement slots
- **Unit-based 1v1 Combat**: Individual units select and fight enemy targets, multiple units can gang up, simultaneous damage application
  - Target persistence: Units keep same target until it dies
- YAML → Pydantic → Objects (config/loader.py)
- Zone caching: Global _zone_cache, spatial indexing (10x10 grid) for O(n) overlap detection
- Event logging: ActionLog tracks all events (max 1000), auto-trimming
- Dimetric projection: TILE_WIDTH=64, TILE_HEIGHT=32, Camera handles screen↔world transformation
- State machines: Hero (available/attached/dead/resurrecting), Combat (in_progress/won/destroyed)

---

## TECH STACK & STATS

**Stack:** Python 3.12+, pygame-ce 2.5+, pydantic 2.0+, pytest, mypy, ruff, uv

**Code:** 51 Python modules (18 UI, 21 gameplay, 3 interface, 2 game loop, 1 config, 1 AI, 1 exceptions), 6 YAML config files

**Tests:** 291 tests (19 interface, 272 existing) - 100% pass rate

**Removed Dependencies:** blessed (terminal UI library - no longer needed)

---

## QUICK REFERENCE FOR CLAUDE CODE

**When working with:**

- **Game Interface/API:** See interface/ package (game_interface.py, data_types.py, formatters.py) - **START HERE for new UIs or tests**
- **Units/Companies:** See units/ package (unit.py, company.py, heroes.py)
- **Settlements/Buildings:** See settlements/ package (settlement.py, components.py)
- **Resources/Economy:** See economy/ package (resources.py, production.py)
- **Combat:** See combat/ package (combat.py, damage.py)
- **Map/Terrain:** See map/ package (tile.py, map.py)
- **Zones:** See zones/ package (zones.py)
- **UI/Graphics:** See pygame_ui/ package (18 modules) - **Now uses interface/ layer exclusively**
- **Game State:** See game_loop/ package (game_state.py, action_log.py)
- **Configuration:** See config/ package (loader.py) and data/ directory
- **AI:** See ai/ package (ai_player.py)
- **Exceptions:** See exceptions.py

**Common File Paths:**
- Game data: `data/` (units, components, maps, rules)
- Source code: `src/vibe_game/`
- Tests: `tests/`

**Entry Points:**
- Pygame UI: `python -m vibe_game` or `python -m vibe_game.pygame_ui`
- Tests: `pytest` or `uv run pytest`
- Linting: `uv run ruff check .`
- Type checking: `uv run mypy .`
- Pre-commit: `uv run pre-commit run --all-files`

**Configuration Files:**
- Game rules: `data/game_rules.yaml`
- Units: `data/units/*.yaml`
- Components: `data/components/*.yaml`
- Maps: `data/maps/*.yaml`
- Company templates: `data/company_templates.yaml`
