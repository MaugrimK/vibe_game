"""Combat system implementation (US4).

This module implements combat resolution mechanics:
- CombatEngagement entity for tracking active combats
- Combat triggering when ZoCs overlap
- Round-based combat resolution
- Combat finalization and cleanup
"""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState
    from vibe_game.units.company import Company


def check_settlement_capture(
    game_state: "GameState", victor_position: tuple[int, int]
) -> str | None:
    """Check if victor's position contains a settlement and return settlement ID if captured.

    Args:
        game_state: The current game state
        victor_position: The coordinates of the victorious company

    Returns:
        Settlement ID if a settlement exists at victor's position, None otherwise.
    """
    # Check all factions for settlements at this position
    for faction in game_state.factions:
        for settlement in faction.settlements:
            if settlement.position == victor_position:
                return settlement.id

    return None


@dataclass
class CombatEngagement:
    """Represents an active combat between two companies.

    Attributes:
        id: Unique identifier for this combat
        attacker: The attacking company
        defender: The defending company
        round_number: Current combat round (starts at 0)
        combat_log: Log of combat events for replay/debugging
        status: Combat status (in_progress, attacker_won, defender_won, both_destroyed)
        initial_attacker_units: Attacker unit count at combat start
        initial_defender_units: Defender unit count at combat start
        attacker_casualties: Cumulative attacker casualties
        defender_casualties: Cumulative defender casualties
        total_damage_to_attacker: Cumulative damage dealt to attacker
        total_damage_to_defender: Cumulative damage dealt to defender
        attacker_position: Attacker map coordinates
        defender_position: Defender map coordinates
        target_assignments: Maps each unit to its current combat target (1v1 tracking)
        attacker_upkeep: Original upkeep of attacker company (for consumption rate cleanup)
        defender_upkeep: Original upkeep of defender company (for consumption rate cleanup)
    """

    id: str
    attacker: "Company"
    defender: "Company"
    round_number: int = 0
    combat_log: list[str] = field(default_factory=list)
    status: str = "in_progress"
    # Enhanced statistics for action logging (feature 005)
    initial_attacker_units: int = 0
    initial_defender_units: int = 0
    attacker_casualties: int = 0
    defender_casualties: int = 0
    total_damage_to_attacker: int = 0
    total_damage_to_defender: int = 0
    attacker_position: tuple[int, int] = (0, 0)
    defender_position: tuple[int, int] = (0, 0)
    # Unit-to-unit combat tracking
    target_assignments: dict = field(default_factory=dict)
    # Original upkeep values (captured at combat start, before units die)
    attacker_upkeep: dict[str, int] = field(default_factory=dict)
    defender_upkeep: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate combat engagement after initialization."""
        # Validate status
        valid_statuses = ["in_progress", "attacker_won", "defender_won", "both_destroyed"]
        if self.status not in valid_statuses:
            raise ValueError(f"Invalid status '{self.status}'. Must be one of {valid_statuses}")

        # Validate that attacker and defender are from different factions
        if self.attacker.owner_id == self.defender.owner_id:
            raise ValueError(
                "Attacker and defender must be from different factions. "
                f"Both belong to faction '{self.attacker.owner_id}'"
            )


def trigger_combat(
    game_state: "GameState", attacker: "Company", defender: "Company"
) -> CombatEngagement:
    """Trigger combat between two companies.

    Creates a CombatEngagement and adds it to the game state's active combats list.

    Args:
        game_state: The current game state
        attacker: The attacking company
        defender: The defending company

    Returns:
        The created CombatEngagement

    Raises:
        ValueError: If attacker and defender are from the same faction
    """
    # Generate a unique combat ID
    combat_id = f"combat_{len(game_state.active_combats) + 1}"

    # Calculate initial unit counts
    initial_attacker_units = len(attacker.units)
    initial_defender_units = len(defender.units)

    # Capture original upkeep values (before any units die)
    # This is critical for properly updating consumption_rate when companies are destroyed
    attacker_upkeep = attacker.get_total_upkeep()
    defender_upkeep = defender.get_total_upkeep()

    # Create the combat engagement
    combat = CombatEngagement(
        id=combat_id,
        attacker=attacker,
        defender=defender,
        initial_attacker_units=initial_attacker_units,
        initial_defender_units=initial_defender_units,
        attacker_position=attacker.position,
        defender_position=defender.position,
        attacker_upkeep=attacker_upkeep,
        defender_upkeep=defender_upkeep,
    )

    # Add to active combats
    game_state.active_combats.append(combat)

    # Log combat initiation event (feature 005 - US1)
    from vibe_game.game_loop.action_log import ActorType

    actor: ActorType = "Player"  # Default to Player
    for faction in game_state.factions:
        if attacker.owner_id == faction.id:
            actor = "Player" if not faction.is_ai else "Opponent"
            break

    game_state.action_log.log_event(
        event_type="combat_initiated",
        actor=actor,
        turn=game_state.tick_count,
        details={
            "combat_id": combat.id,
            "attacker_company_id": attacker.id,
            "defender_company_id": defender.id,
            "attacker_position": combat.attacker_position,
            "defender_position": combat.defender_position,
            "attacker_units": combat.initial_attacker_units,
            "defender_units": combat.initial_defender_units,
        },
    )

    return combat


def resolve_combat_round(game_state: "GameState", combat: CombatEngagement) -> None:
    """Resolve one round of unit-based 1v1 combat.

    New combat system (unit-based):
    1. Assign targets: Each unit randomly selects an enemy if it doesn't have a living target
    2. Calculate damage: All unit pairs exchange blows simultaneously
    3. Apply damage: Update all unit health values at once
    4. Remove dead units: Clean up destroyed units and their target assignments
    5. Check end conditions: Combat ends when one side has no living units

    Args:
        game_state: The current game state (for RNG)
        combat: The combat engagement to resolve

    Side Effects:
        - Modifies unit health in both companies
        - Removes destroyed units from companies
        - Updates target_assignments in combat
        - Updates combat status
        - Increments combat round_number
        - Adds entries to combat_log
    """
    from vibe_game.combat.damage import calculate_damage

    attacker = combat.attacker
    defender = combat.defender

    # Get all living units from both sides
    attacker_units = [u for u in attacker.units if u.health > 0]
    defender_units = [u for u in defender.units if u.health > 0]

    # Track initial counts for statistics
    initial_attacker_count = len(attacker_units)
    initial_defender_count = len(defender_units)

    # Log round start
    combat.combat_log.append(f"Round {combat.round_number + 1} begins")

    # Phase 1: Assign targets for units that don't have a living target
    # Note: We use id(unit) as dictionary key since Unit objects are not hashable
    for unit in attacker_units:
        # Check if unit has no target or target is dead
        target_id = combat.target_assignments.get(id(unit))
        # Find the actual target object if it exists
        current_target = None
        if target_id is not None:
            # Search for the target in defender units
            for def_unit in defender_units:
                if id(def_unit) == target_id:
                    current_target = def_unit
                    break

        if current_target is None or current_target.health <= 0:
            # Randomly select a new target from living defenders
            if defender_units:
                new_target = game_state.rng.choice(defender_units)
                combat.target_assignments[id(unit)] = id(new_target)

    for unit in defender_units:
        # Check if unit has no target or target is dead
        target_id = combat.target_assignments.get(id(unit))
        # Find the actual target object if it exists
        current_target = None
        if target_id is not None:
            # Search for the target in attacker units
            for att_unit in attacker_units:
                if id(att_unit) == target_id:
                    current_target = att_unit
                    break

        if current_target is None or current_target.health <= 0:
            # Randomly select a new target from living attackers
            if attacker_units:
                new_target = game_state.rng.choice(attacker_units)
                combat.target_assignments[id(unit)] = id(new_target)

    # Phase 2: Calculate damage for all pairs simultaneously
    damage_to_apply: dict[int, int] = {}  # Maps unit id to damage amount

    # Calculate damage from attacker units to their targets
    for unit in attacker_units:
        target_id = combat.target_assignments.get(id(unit))
        if target_id is not None:
            # Find the target unit
            target = None
            for def_unit in defender_units:
                if id(def_unit) == target_id:
                    target = def_unit
                    break

            if target and target.health > 0:
                damage = calculate_damage(unit, target, game_state.rng)
                damage_to_apply[target_id] = damage_to_apply.get(target_id, 0) + damage

    # Calculate damage from defender units to their targets
    for unit in defender_units:
        target_id = combat.target_assignments.get(id(unit))
        if target_id is not None:
            # Find the target unit
            target = None
            for att_unit in attacker_units:
                if id(att_unit) == target_id:
                    target = att_unit
                    break

            if target and target.health > 0:
                damage = calculate_damage(unit, target, game_state.rng)
                damage_to_apply[target_id] = damage_to_apply.get(target_id, 0) + damage

    # Phase 3: Apply all damage simultaneously
    total_damage_to_attacker = 0
    total_damage_to_defender = 0

    for unit_id, damage in damage_to_apply.items():
        # Find the unit and apply damage
        unit_found = False
        for unit in attacker_units:
            if id(unit) == unit_id:
                unit.health -= damage
                total_damage_to_attacker += damage
                unit_found = True
                break

        if not unit_found:
            for unit in defender_units:
                if id(unit) == unit_id:
                    unit.health -= damage
                    total_damage_to_defender += damage
                    break

    # Track round statistics for action logging
    combat.total_damage_to_attacker += total_damage_to_attacker
    combat.total_damage_to_defender += total_damage_to_defender

    # Log damage dealt
    combat.combat_log.append(
        f"  Attacker dealt {total_damage_to_defender} damage, "
        f"Defender dealt {total_damage_to_attacker} damage"
    )

    # Phase 4: Remove destroyed units and clean up target assignments
    # Remove dead units from companies
    attacker.units = [u for u in attacker.units if u.health > 0]
    defender.units = [u for u in defender.units if u.health > 0]

    # Count casualties this round
    current_attacker_count = len(attacker.units)
    current_defender_count = len(defender.units)

    round_attacker_casualties = initial_attacker_count - current_attacker_count
    round_defender_casualties = initial_defender_count - current_defender_count

    combat.attacker_casualties += round_attacker_casualties
    combat.defender_casualties += round_defender_casualties

    # Log casualties
    if round_attacker_casualties > 0:
        combat.combat_log.append(f"  Attacker lost {round_attacker_casualties} unit(s)")
    if round_defender_casualties > 0:
        combat.combat_log.append(f"  Defender lost {round_defender_casualties} unit(s)")

    # Clean up target assignments for dead units
    # Get all unit IDs for currently living units
    living_unit_ids = set()
    for unit in attacker_units:
        if unit.health > 0:
            living_unit_ids.add(id(unit))
    for unit in defender_units:
        if unit.health > 0:
            living_unit_ids.add(id(unit))

    # Remove assignments for dead units
    dead_unit_ids = [uid for uid in combat.target_assignments.keys() if uid not in living_unit_ids]
    for dead_unit_id in dead_unit_ids:
        del combat.target_assignments[dead_unit_id]

    # Phase 5: Check end conditions (only elimination, no morale)
    attacker_alive = len(attacker.units) > 0
    defender_alive = len(defender.units) > 0

    # Determine combat outcome
    if not attacker_alive and not defender_alive:
        combat.status = "both_destroyed"
        combat.combat_log.append("  Both companies destroyed!")
    elif not defender_alive:
        combat.status = "attacker_won"
        combat.combat_log.append("  Defender eliminated!")
    elif not attacker_alive:
        combat.status = "defender_won"
        combat.combat_log.append("  Attacker eliminated!")

    # Log combat progress event (feature 005)
    from vibe_game.game_loop.action_log import ActorType

    actor: ActorType = "Player"  # Default to Player
    for faction in game_state.factions:
        if attacker.owner_id == faction.id:
            actor = "Player" if not faction.is_ai else "Opponent"
            break

    # Build details dict for combat_progress event
    progress_details: dict[str, int | str | dict[str, int | str] | None] = {
        "combat_id": combat.id,
        "round_number": combat.round_number + 1,  # 1-indexed for display
        "damage_to_attacker": total_damage_to_attacker,
        "damage_to_defender": total_damage_to_defender,
        "attacker_casualties": round_attacker_casualties,
        "defender_casualties": round_defender_casualties,
    }

    game_state.action_log.log_event(
        event_type="combat_progress",
        actor=actor,
        turn=game_state.tick_count,
        details=progress_details,
    )

    # Increment round number
    combat.round_number += 1


def finalize_combat(game_state: "GameState", combat: CombatEngagement) -> None:
    """Finalize combat after it ends.

    Performs cleanup after combat resolution:
    1. Grant experience to surviving companies
    2. Remove destroyed companies from factions and map
    3. Remove combat from active_combats list

    Args:
        game_state: The current game state
        combat: The completed combat engagement

    Side Effects:
        - Updates company experience
        - Removes destroyed companies from factions
        - Clears tile occupancy for destroyed companies
        - Removes combat from game_state.active_combats
    """
    # Grant experience to survivors (base amount: 10 XP per combat)
    experience_gain = 10

    if combat.status == "attacker_won":
        combat.attacker.experience += experience_gain
    elif combat.status == "defender_won":
        combat.defender.experience += experience_gain
    # If both_destroyed, neither gains experience

    # Remove destroyed companies
    def remove_company_if_destroyed(company: "Company", original_upkeep: dict[str, int]) -> None:
        """Helper to remove company if all units are dead.

        Args:
            company: The company to check and potentially remove
            original_upkeep: The original upkeep values captured at combat start
        """
        # Check if all units are dead
        all_dead = len(company.units) == 0 or all(unit.health <= 0 for unit in company.units)

        if all_dead:
            # Find the faction that owns this company
            for faction in game_state.factions:
                if faction.id == company.owner_id:
                    # Remove upkeep from faction's consumption rates
                    # Use original_upkeep instead of company.get_total_upkeep()
                    # because units have already been removed from company
                    for resource_type, amount in original_upkeep.items():
                        if resource_type in faction.resources:
                            faction.resources[resource_type].consumption_rate -= amount

                    # Remove from faction's company list
                    if company in faction.companies:
                        faction.companies.remove(company)
                    break

            # Clear tile occupancy
            if game_state.map:
                tile = game_state.map.get_tile(*company.position)
                if tile and tile.occupant == company:
                    tile.occupant = None

    remove_company_if_destroyed(combat.attacker, combat.attacker_upkeep)
    remove_company_if_destroyed(combat.defender, combat.defender_upkeep)

    # Log the combat_concluded event (T035 - User Story 3)
    # Determine actor based on which company belongs to player
    from vibe_game.game_loop.action_log import ActorType

    actor: ActorType = "Player"  # Default to Player
    for faction in game_state.factions:
        if combat.attacker.owner_id == faction.id:
            actor = "Player" if not faction.is_ai else "Opponent"
            break

    # Determine victor from combat status
    victor = None
    if combat.status == "attacker_won":
        victor = combat.attacker.id
    elif combat.status == "defender_won":
        victor = combat.defender.id
    # both_destroyed case: victor remains None

    # Calculate surviving units
    attacker_surviving_units = len([u for u in combat.attacker.units if u.health > 0])
    defender_surviving_units = len([u for u in combat.defender.units if u.health > 0])

    # Check for settlement capture (victor must survive and be at a settlement position)
    settlement_captured = None
    if victor == combat.attacker.id and attacker_surviving_units > 0:
        # Attacker won - check at defender's (and now attacker's) position
        settlement_captured = check_settlement_capture(game_state, combat.attacker.position)
    elif victor == combat.defender.id and defender_surviving_units > 0:
        # Defender won - check at defender's position
        settlement_captured = check_settlement_capture(game_state, combat.defender.position)

    game_state.action_log.log_event(
        event_type="combat_concluded",
        actor=actor,
        turn=game_state.tick_count,
        details={
            "combat_id": combat.id,
            "attacker_company_id": combat.attacker.id,
            "defender_company_id": combat.defender.id,
            "outcome": combat.status,
            "victor": victor,
            "rounds": combat.round_number,
            "attacker_casualties": combat.attacker_casualties,
            "defender_casualties": combat.defender_casualties,
            "attacker_initial_units": combat.initial_attacker_units,
            "defender_initial_units": combat.initial_defender_units,
            "attacker_surviving_units": attacker_surviving_units,
            "defender_surviving_units": defender_surviving_units,
            "settlement_captured": settlement_captured,
        },
    )

    # Remove combat from active combats
    if combat in game_state.active_combats:
        game_state.active_combats.remove(combat)
