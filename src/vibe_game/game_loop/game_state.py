"""Game state management and initialization."""

import logging
import random
from dataclasses import dataclass, field
from typing import Any

from vibe_game.economy.production import update_economy
from vibe_game.economy.resources import Faction, Resource
from vibe_game.game_loop.action_log import ActionLog
from vibe_game.map.map import Map
from vibe_game.zones.zones import Zone, check_zone_overlap, get_entities_in_zone

logger = logging.getLogger(__name__)


@dataclass
class GameState:
    """Top-level game state container.

    Attributes:
        tick_count: Current game tick
        tick_mode: Game mode (turn-based or real-time)
        seed: RNG seed for deterministic replay
        factions: All factions in the game
        map: Game map
        active_combats: List of ongoing combat engagements
        rng: Random number generator instance
        turn_events: Events from the last turn (for UI display)
        action_log: Comprehensive action log for dual-player stats view
    """

    tick_count: int = 0
    tick_mode: str = "turn-based"
    seed: int | None = None
    factions: list[Faction] = field(default_factory=list)
    map: Map | None = None
    active_combats: list[Any] = field(default_factory=list)
    rng: random.Random = field(default_factory=random.Random, init=False)
    turn_events: list[dict[str, Any]] = field(default_factory=list)
    action_log: ActionLog = field(default_factory=lambda: ActionLog(max_events=1000))

    def __post_init__(self) -> None:
        """Initialize RNG with seed if provided."""
        if self.seed is not None:
            self.rng = random.Random(self.seed)
        else:
            self.rng = random.Random()


def initialize_game(seed: int | None = None) -> GameState:
    """Initialize a new game with default settings.

    Args:
        seed: Optional RNG seed for deterministic behavior

    Returns:
        Initialized GameState with factions, map, and resources
    """
    logger.info("Initializing new game (seed=%s)", seed)

    # Create game state (RNG will be initialized in __post_init__)
    game_state = GameState(
        tick_count=0,
        tick_mode="turn-based",
        seed=seed,
        active_combats=[],
    )

    # Create default map (50x50 as per spec)
    game_state.map = Map(width=50, height=50)
    logger.info("Created game map: %dx%d", game_state.map.width, game_state.map.height)

    # Create player faction
    player_faction = _create_faction(
        faction_id="player1",
        faction_name="Player",
        is_ai=False,
        starting_gold=4000,
    )
    game_state.factions.append(player_faction)
    logger.info("Created player faction: %s", player_faction.name)

    # Create AI faction
    ai_faction = _create_faction(
        faction_id="ai1",
        faction_name="AI Opponent",
        is_ai=True,
        starting_gold=500,
    )
    game_state.factions.append(ai_faction)
    logger.info("Created AI faction: %s", ai_faction.name)

    logger.info("Game initialization complete")
    return game_state


def create_test_scenario(seed: int | None = None) -> GameState:
    """Create a test scenario with starting settlements and companies for testing.

    This creates a more interesting game state than initialize_game() by placing
    initial settlements and companies on the map for both player and AI, loading
    terrain and resource nodes from the default map configuration.

    Args:
        seed: Optional RNG seed for deterministic behavior

    Returns:
        GameState with starting settlements and companies placed
    """
    from pathlib import Path

    from vibe_game.config.loader import load_all_units, load_map_from_yaml
    from vibe_game.settlements.settlement import build_settlement
    from vibe_game.units.company import Company
    from vibe_game.units.unit import Unit

    # Initialize basic game state
    game_state = initialize_game(seed)

    if game_state.map is None:
        raise ValueError("Map not initialized")

    # Load default map configuration
    project_root = Path(__file__).parent.parent.parent.parent
    map_file = project_root / "data" / "maps" / "default_map.yaml"

    try:
        map_config = load_map_from_yaml(map_file)
        logger.info("Loaded map configuration from %s", map_file)

        # Apply terrain from config
        if "terrains" in map_config:
            for terrain_def in map_config["terrains"]:
                x, y = terrain_def["x"], terrain_def["y"]
                terrain_type = terrain_def["terrain"]
                tile = game_state.map.get_tile(x, y)
                if tile:
                    tile.terrain_type = terrain_type
                    tile.passable = terrain_type != "water"
                    logger.debug("Set terrain at (%d, %d) to %s", x, y, terrain_type)

        # Apply resource nodes from config
        if "resource_nodes" in map_config:
            for node_def in map_config["resource_nodes"]:
                x, y = node_def["x"], node_def["y"]
                resource_type = node_def["resource_type"]
                tile = game_state.map.get_tile(x, y)
                if tile:
                    tile.resource_node = resource_type
                    game_state.map.resource_nodes[(x, y)] = resource_type
                    logger.debug("Placed %s resource node at (%d, %d)", resource_type, x, y)

        logger.info(
            "Applied %d terrain tiles and %d resource nodes from config",
            len(map_config.get("terrains", [])),
            len(map_config.get("resource_nodes", [])),
        )

    except Exception as e:
        logger.warning("Failed to load map configuration: %s. Using default empty map.", e)

    # Get factions
    player_faction = next(f for f in game_state.factions if not f.is_ai)
    ai_faction = next(f for f in game_state.factions if f.is_ai)

    # Create starting settlements for player (bottom-left area)
    build_settlement(
        faction=player_faction,
        position=(10, 10),
        name="Player Capital",
        game_map=game_state.map,
        cost=0,  # Free starting settlement
    )
    logger.info("Created player settlement at (10, 10)")

    # Create starting settlements for AI (top-right area)
    build_settlement(
        faction=ai_faction,
        position=(40, 40),
        name="AI Capital",
        game_map=game_state.map,
        cost=0,  # Free starting settlement
    )
    logger.info("Created AI settlement at (40, 40)")

    # Load unit configurations for creating starting companies
    units_dir = project_root / "data" / "units"
    try:
        unit_configs = load_all_units(units_dir)
        logger.info("Loaded %d unit configurations", len(unit_configs))

        # Create a starting company for the player
        if "militia" in unit_configs and "captain" in unit_configs:
            militia_config = unit_configs["militia"]
            captain_config = unit_configs["captain"]

            # Create units (1 captain + 4 militia)
            units = []

            # Add captain
            units.append(
                Unit(
                    type=captain_config.type,
                    name=captain_config.name,
                    category=captain_config.category,
                    max_health=captain_config.max_health,
                    attack=captain_config.attack,
                    defense=captain_config.defense,
                    upkeep=captain_config.upkeep,
                )
            )

            # Add militia units
            for _ in range(4):
                units.append(
                    Unit(
                        type=militia_config.type,
                        name=militia_config.name,
                        category=militia_config.category,
                        max_health=militia_config.max_health,
                        attack=militia_config.attack,
                        defense=militia_config.defense,
                        upkeep=militia_config.upkeep,
                    )
                )

            # Create player company
            player_company = Company(
                id="player_starting_company",
                position=(12, 12),
                owner_id=player_faction.id,
                units=units,
            )
            player_faction.companies.append(player_company)

            # Update resource consumption rates (unit upkeep)
            upkeep = player_company.get_total_upkeep()
            for resource_type, amount in upkeep.items():
                if resource_type in player_faction.resources:
                    player_faction.resources[resource_type].consumption_rate += amount

            # Place company on map
            tile = game_state.map.get_tile(12, 12)
            if tile:
                tile.occupant = player_company

            logger.info("Created starting company for player at (12, 12)")

        # Create a starting company for the AI
        if "militia" in unit_configs and "captain" in unit_configs:
            militia_config = unit_configs["militia"]
            captain_config = unit_configs["captain"]

            # Create units (1 captain + 4 militia)
            units = []

            # Add captain
            units.append(
                Unit(
                    type=captain_config.type,
                    name=captain_config.name,
                    category=captain_config.category,
                    max_health=captain_config.max_health,
                    attack=captain_config.attack,
                    defense=captain_config.defense,
                    upkeep=captain_config.upkeep,
                )
            )

            # Add militia units
            for _ in range(4):
                units.append(
                    Unit(
                        type=militia_config.type,
                        name=militia_config.name,
                        category=militia_config.category,
                        max_health=militia_config.max_health,
                        attack=militia_config.attack,
                        defense=militia_config.defense,
                        upkeep=militia_config.upkeep,
                    )
                )

            # Create AI company
            ai_company = Company(
                id="ai_starting_company",
                position=(38, 38),
                owner_id=ai_faction.id,
                units=units,
            )
            ai_faction.companies.append(ai_company)

            # Update resource consumption rates (unit upkeep)
            upkeep = ai_company.get_total_upkeep()
            for resource_type, amount in upkeep.items():
                if resource_type in ai_faction.resources:
                    ai_faction.resources[resource_type].consumption_rate += amount

            # Place company on map
            tile = game_state.map.get_tile(38, 38)
            if tile:
                tile.occupant = ai_company

            logger.info("Created starting company for AI at (38, 38)")

    except Exception as e:
        logger.warning("Failed to create starting companies: %s", e)

    logger.info("Test scenario creation complete")
    return game_state


def _create_faction(
    faction_id: str,
    faction_name: str,
    is_ai: bool,
    starting_gold: int = 1000,
) -> Faction:
    """Create a faction with initial resources.

    Args:
        faction_id: Unique faction identifier
        faction_name: Display name
        is_ai: Whether this is an AI faction
        starting_gold: Starting gold amount

    Returns:
        Initialized Faction
    """
    # Create resources
    resources = {
        "gold": Resource(
            type="gold", stockpile=starting_gold, production_rate=0, consumption_rate=0
        ),
        "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
        "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
        "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
        "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
    }

    return Faction(
        id=faction_id,
        name=faction_name,
        is_ai=is_ai,
        resources=resources,
        settlements=[],
        companies=[],
    )


def advance_tick(game_state: GameState) -> list[dict[str, Any]]:
    """Advance the game state by one tick.

    Executes all per-tick game logic including:
    - Economy updates (resource production/consumption)
    - Zone updates
    - Combat processing
    - Unit updates
    - AI decision-making

    Args:
        game_state: The game state to advance

    Returns:
        List of events that occurred during the turn (AI actions, combats, etc.)

    Side Effects:
        - Increments tick_count
        - Updates all faction economies
        - Checks ZoC overlaps and triggers combat
        - Heals companies in friendly ZoS
        - Processes combats (when implemented)
        - Runs AI (when implemented)
        - Stores events in game_state.turn_events
    """
    logger.debug("=== Advancing to tick %d ===", game_state.tick_count + 1)

    # Clear previous turn events
    game_state.turn_events = []

    # Phase 1: Update economy for all factions
    logger.debug("Phase 1: Updating economy")
    for faction in game_state.factions:
        old_gold = faction.resources["gold"].stockpile
        update_economy(faction)
        new_gold = faction.resources["gold"].stockpile

        # Track economy events for AI factions
        if faction.is_ai and new_gold != old_gold:
            game_state.turn_events.append(
                {
                    "type": "economy_update",
                    "faction_id": faction.id,
                    "faction_name": faction.name,
                    "gold_change": new_gold - old_gold,
                    "gold_total": new_gold,
                }
            )

        logger.debug(
            "Faction %s: gold=%d (prod=%d, cons=%d)",
            faction.name,
            faction.resources["gold"].stockpile,
            faction.resources["gold"].production_rate,
            faction.resources["gold"].consumption_rate,
        )

    # Phase 2: Check for ZoC overlaps and trigger combat
    logger.debug("Phase 2: Checking ZoC overlaps")
    _check_zoc_overlaps_and_trigger_combat(game_state)

    # Phase 3: Heal companies in friendly ZoS
    logger.debug("Phase 3: Healing companies in ZoS")
    _heal_companies_in_zos(game_state)

    # Phase 4: Process combat engagements
    logger.debug("Phase 4: Processing %d active combats", len(game_state.active_combats))
    combat_events = _process_active_combats(game_state)
    game_state.turn_events.extend(combat_events)

    # Phase 5: Run AI decision-making (US6 - T123)
    logger.debug("Phase 5: Running AI decisions")
    ai_events = _run_ai_decisions(game_state)
    game_state.turn_events.extend(ai_events)

    # Log turn end event for player (T091)
    # This logs the end of the player's turn before AI actions were processed
    player_faction = next((f for f in game_state.factions if not f.is_ai), None)
    if player_faction:
        game_state.action_log.log_event(
            event_type="turn_end",
            actor="Player",
            turn=game_state.tick_count,
            details={},
        )

    # Increment tick count
    game_state.tick_count += 1
    logger.info("Tick %d complete", game_state.tick_count)

    return game_state.turn_events


def _check_zoc_overlaps_and_trigger_combat(game_state: GameState) -> None:
    """Check all company ZoCs for overlap with enemy companies and trigger combat.

    Args:
        game_state: Current game state

    Side Effects:
        - Creates CombatEngagement objects when enemy ZoCs overlap
        - Adds combats to game_state.active_combats
    """
    from vibe_game.units.company import Company

    # Get all companies from all factions
    all_companies: list[tuple[str, Company]] = []
    for faction in game_state.factions:
        for company in faction.companies:
            all_companies.append((faction.id, company))

    # Check each pair of companies for ZoC overlap
    for i, (faction_id_1, company_1) in enumerate(all_companies):
        for faction_id_2, company_2 in all_companies[i + 1 :]:
            # Skip if same faction (friendly)
            if faction_id_1 == faction_id_2:
                continue

            # Create ZoC zones for both companies
            zone_1 = Zone(
                center=company_1.position,
                radius=company_1.zone_of_control_radius,
                zone_type="ZoC",
                owner_id=faction_id_1,
            )
            zone_2 = Zone(
                center=company_2.position,
                radius=company_2.zone_of_control_radius,
                zone_type="ZoC",
                owner_id=faction_id_2,
            )

            # Check for overlap
            if check_zone_overlap(zone_1, zone_2):
                logger.info(
                    "ZoC overlap detected: %s vs %s at positions %s and %s",
                    company_1.id,
                    company_2.id,
                    company_1.position,
                    company_2.position,
                )
                # Check if combat already exists for these companies
                combat_exists = any(
                    (combat.attacker == company_1 and combat.defender == company_2)
                    or (combat.attacker == company_2 and combat.defender == company_1)
                    for combat in game_state.active_combats
                )

                if not combat_exists:
                    # Trigger combat
                    from vibe_game.combat.combat import trigger_combat

                    trigger_combat(game_state, company_1, company_2)


def _heal_companies_in_zos(game_state: GameState) -> None:
    """Heal companies that are within friendly Zone of Supply.

    Args:
        game_state: Current game state

    Side Effects:
        - Increases health of units in companies within friendly ZoS
    """
    # Skip if no map exists
    if game_state.map is None:
        return

    # Get all settlements from all factions
    for faction in game_state.factions:
        for settlement in faction.settlements:
            # Create ZoS zone for this settlement
            zone = Zone(
                center=settlement.position,
                radius=settlement.zone_of_supply_radius,
                zone_type="ZoS",
                owner_id=faction.id,
            )

            # Find all entities in this zone
            entities = get_entities_in_zone(zone, game_state.map)

            # Heal units in companies that belong to the same faction
            from vibe_game.units.company import Company

            for entity in entities:
                if isinstance(entity, Company) and entity.owner_id == faction.id:
                    # Heal all units in the company
                    logger.debug(
                        "Healing company %s in ZoS of settlement %s", entity.id, settlement.name
                    )
                    _heal_company_units(entity)


def _heal_company_units(company: Any, heal_rate: int = 10) -> None:
    """Heal all units in a company by a fixed amount per tick.

    Args:
        company: Company to heal
        heal_rate: Amount of health to restore per tick (default: 10)

    Side Effects:
        - Increases health of all units in company towards max_health
    """
    # Heal all units
    for unit in company.units:
        unit.health = min(unit.max_health, unit.health + heal_rate)


def _process_active_combats(game_state: GameState) -> list[dict[str, Any]]:
    """Process all active combat engagements.

    Resolves one round for each active combat and finalizes completed combats.

    Args:
        game_state: Current game state

    Returns:
        List of combat events that occurred

    Side Effects:
        - Resolves combat rounds for all active combats
        - Finalizes and removes completed combats from active_combats
        - Updates company health, morale, and experience
        - Removes destroyed companies
    """
    from vibe_game.combat.combat import finalize_combat, resolve_combat_round

    events: list[dict[str, Any]] = []

    # Process each combat (use list() to avoid modification during iteration)
    for combat in list(game_state.active_combats):
        # Resolve one round of combat
        resolve_combat_round(game_state, combat)

        # Record combat event
        events.append(
            {
                "type": "combat",
                "attacker_id": combat.attacker.id if hasattr(combat, "attacker") else "unknown",
                "defender_id": combat.defender.id if hasattr(combat, "defender") else "unknown",
                "round": combat.current_round if hasattr(combat, "current_round") else 1,
            }
        )

        # If combat ended, finalize it
        if combat.status != "in_progress":
            finalize_combat(game_state, combat)

    return events


def _run_ai_decisions(game_state: GameState) -> list[dict[str, Any]]:
    """Run AI decision-making for all AI-controlled factions.

    For each AI faction, evaluates the current game state and executes
    the highest priority action if one is available.

    Args:
        game_state: Current game state

    Returns:
        List of AI action events

    Side Effects:
        - Executes AI actions (build components, recruit companies, expand, etc.)
        - Modifies faction resources, settlements, and companies
    """
    from vibe_game.ai.ai_player import make_ai_decision
    from vibe_game.interface.game_interface import GameInterface

    events: list[dict[str, Any]] = []

    # Create game interface for AI to use
    game_interface = GameInterface(game_state)

    for faction in game_state.factions:
        if faction.is_ai:
            # Get AI decision and execute through interface
            action_taken = make_ai_decision(faction, game_state, game_interface)

            if action_taken:
                logger.info("AI faction %s executed an action", faction.name)
                # Record AI action event
                events.append(
                    {
                        "type": "ai_action",
                        "faction_id": faction.id,
                        "faction_name": faction.name,
                    }
                )
            else:
                logger.debug("AI faction %s has no action to execute", faction.name)

    return events


def get_game_state_snapshot(game_state: GameState) -> dict[str, Any]:
    """Convert GameState to a dictionary for serialization.

    Produces a JSON-serializable snapshot of the complete game state,
    useful for debugging, testing, and potential save/load functionality.

    Args:
        game_state: The game state to serialize

    Returns:
        Dictionary representation of the game state, including:
        - Tick count and game mode
        - All factions with resources, settlements, companies, and heroes
        - Map dimensions
        - Active combats

    Note:
        The random number generator (rng) is not serialized as it contains
        non-serializable state. The seed can be used to recreate it.
    """
    logger.debug("Creating game state snapshot at tick %d", game_state.tick_count)

    snapshot: dict[str, Any] = {
        "tick_count": game_state.tick_count,
        "tick_mode": game_state.tick_mode,
        "seed": game_state.seed,
        "factions": [],
        "map": None,
        "active_combats": [],
    }

    # Serialize factions
    for faction in game_state.factions:
        # Calculate support used (total units across all companies)
        support_used = sum(
            len(company.units)  # All units
            for company in faction.companies
        )

        faction_data: dict[str, Any] = {
            "id": faction.id,
            "name": faction.name,
            "is_ai": faction.is_ai,
            "resources": {
                name: {
                    "type": resource.type,
                    "stockpile": resource.stockpile,
                    "production_rate": resource.production_rate,
                    "consumption_rate": resource.consumption_rate,
                }
                for name, resource in faction.resources.items()
            },
            "support_limit": faction.support_limit,
            "support_used": support_used,
            "settlements": [],
            "companies": [],
            "hero_pool": [],
        }

        # Serialize settlements
        for settlement in faction.settlements:
            settlement_data = {
                "id": settlement.id,
                "name": settlement.name,
                "position": settlement.position,
                "upgrade_level": settlement.upgrade_level,
                "component_slots": settlement.component_slots,
                "zone_of_supply_radius": settlement.zone_of_supply_radius,
                "zone_of_population_radius": settlement.zone_of_population_radius,
                "components": [
                    {
                        "type": comp.type,
                        "name": comp.name,
                        "production": comp.production,
                        "support_contribution": comp.support_contribution,
                    }
                    for comp in settlement.components
                ],
            }
            faction_data["settlements"].append(settlement_data)

        # Serialize companies
        for company in faction.companies:
            company_data = {
                "id": company.id,
                "position": company.position,
                "owner_id": company.owner_id,
                "zone_of_control_radius": company.zone_of_control_radius,
                "units": [_serialize_unit(unit) for unit in company.units],
            }
            faction_data["companies"].append(company_data)

        snapshot["factions"].append(faction_data)

    # Serialize map
    if game_state.map:
        snapshot["map"] = {
            "width": game_state.map.width,
            "height": game_state.map.height,
        }

    # Serialize active combats
    for combat in game_state.active_combats:
        combat_data = {
            "attacker_id": combat.attacker.id,
            "defender_id": combat.defender.id,
            "round_number": combat.round_number,
            "status": combat.status,
            "combat_log_length": len(combat.combat_log),
        }
        snapshot["active_combats"].append(combat_data)

    logger.debug("Game state snapshot created successfully")
    return snapshot


def _serialize_unit(unit: Any) -> dict[str, Any]:
    """Serialize a Unit to a dictionary.

    Args:
        unit: Unit instance to serialize

    Returns:
        Dictionary with unit data
    """
    return {
        "type": unit.type,
        "name": unit.name,
        "category": unit.category,
        "health": unit.health,
        "max_health": unit.max_health,
        "attack": unit.attack,
        "defense": unit.defense,
        "experience": unit.experience,
    }
