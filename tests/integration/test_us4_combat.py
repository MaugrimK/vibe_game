"""Integration tests for US4: Combat Resolution.

This module tests the complete combat system end-to-end:
- Damage calculation in realistic scenarios
- Company removal when eliminated
- Healing after combat in friendly ZoS

Note: These tests require direct model access to create specific combat scenarios
with custom unit stats and positions. This is acceptable for integration tests
that verify combat mechanics, as GameInterface doesn't provide methods to
create arbitrary combat scenarios for testing purposes.
"""

import pytest

from vibe_game.combat.combat import trigger_combat
from vibe_game.config.loader import UnitConfig
from vibe_game.economy.resources import Faction, Resource
from vibe_game.game_loop.game_state import GameState, advance_tick
from vibe_game.map.map import Map
from vibe_game.settlements.settlement import build_settlement
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


@pytest.fixture
def game_state() -> GameState:
    """Create a game state with two factions for combat testing."""
    game_state = GameState(
        tick_count=0,
        factions=[],
        map=Map(width=50, height=50),
        active_combats=[],
        seed=42,  # Deterministic for testing
    )

    # Create player faction
    player_faction = Faction(
        id="player",
        name="Player",
        is_ai=False,
        resources={
            "gold": Resource(type="gold", stockpile=1000, production_rate=0, consumption_rate=0),
            "wood": Resource(type="wood", stockpile=100, production_rate=0, consumption_rate=0),
            "stone": Resource(type="stone", stockpile=100, production_rate=0, consumption_rate=0),
            "iron": Resource(type="iron", stockpile=100, production_rate=0, consumption_rate=0),
            "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
        },
    )

    # Create AI faction
    ai_faction = Faction(
        id="ai",
        name="AI Enemy",
        is_ai=True,
        resources={
            "gold": Resource(type="gold", stockpile=1000, production_rate=0, consumption_rate=0),
            "wood": Resource(type="wood", stockpile=100, production_rate=0, consumption_rate=0),
            "stone": Resource(type="stone", stockpile=100, production_rate=0, consumption_rate=0),
            "iron": Resource(type="iron", stockpile=100, production_rate=0, consumption_rate=0),
            "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
        },
    )

    game_state.factions = [player_faction, ai_faction]
    return game_state


def test_us4_scenario_1_damage_calculation(game_state: GameState) -> None:
    """US4 Scenario 1: Two companies with known stats fight one round with correct damage.

    Given: Two companies with known attack/defense stats
    When: One combat round is resolved
    Then: Damage is calculated correctly based on stats

    Note: Uses direct model access to create companies with specific stats for testing.
    """
    player_faction = game_state.factions[0]
    ai_faction = game_state.factions[1]

    # Create player company with known stats
    player_unit = Unit.from_config(
        UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=150,
            attack=20,  # High attack
            defense=15,
            upkeep={},
        )
    )

    player_company = Company(
        id="player_company",
        position=(25, 25),
        owner_id=player_faction.id,
        units=[player_unit],
    )

    # Create AI company with known stats
    ai_unit = Unit.from_config(
        UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=10,  # Lower attack
            defense=8,  # Lower defense
            upkeep={},
        )
    )

    ai_company = Company(
        id="ai_company",
        position=(27, 27),
        owner_id=ai_faction.id,
        units=[ai_unit],
    )

    # Add companies to factions
    player_faction.companies.append(player_company)
    ai_faction.companies.append(ai_company)

    # Record initial health
    player_initial_health = player_unit.health
    ai_initial_health = ai_unit.health

    # Trigger combat
    combat = trigger_combat(game_state, player_company, ai_company)

    # Advance one tick to process one combat round
    advance_tick(game_state)

    # Verify damage was dealt
    # Player has higher attack, AI should take more damage
    assert ai_unit.health < ai_initial_health, "AI should take damage"

    # AI has lower attack, player should take less damage
    assert player_unit.health < player_initial_health, "Player should take some damage"

    # Player should deal more damage than they receive
    player_damage_taken = player_initial_health - player_unit.health
    ai_damage_taken = ai_initial_health - ai_unit.health
    assert (
        ai_damage_taken > player_damage_taken
    ), "Superior stats should result in dealing more damage"

    # Combat should have logged the round
    assert combat.round_number == 1, "One round should have been processed"
    assert len(combat.combat_log) > 0, "Combat log should have entries"


def test_us4_scenario_3_eliminated_company_removed_from_map(
    game_state: GameState,
) -> None:
    """US4 Scenario 3: Company reduced to zero units is removed from map.

    Given: A weak company fighting a strong one
    When: The weak company is completely eliminated
    Then: The company is removed from the map and faction

    Note: Uses direct model access to create companies with specific stats for testing.
    """
    player_faction = game_state.factions[0]
    ai_faction = game_state.factions[1]

    # Create very weak AI company (will be eliminated)
    ai_unit = Unit.from_config(
        UnitConfig(
            type="peasant",
            name="Weak Peasant",
            category="infantry",
            max_health=30,  # Very low health
            attack=3,
            defense=2,
            upkeep={},
        )
    )

    ai_company = Company(
        id="ai_company",
        position=(25, 25),
        owner_id=ai_faction.id,
        units=[ai_unit],
    )

    # Create strong player company (will eliminate enemy)
    player_unit = Unit.from_config(
        UnitConfig(
            type="dragon_knight",
            name="Dragon Swordsman",
            category="infantry",
            max_health=200,
            attack=30,  # Overwhelming attack
            defense=20,
            upkeep={},
        )
    )

    player_company = Company(
        id="player_company",
        position=(27, 27),
        owner_id=player_faction.id,
        units=[player_unit],
    )

    # Add companies to factions and map
    player_faction.companies.append(player_company)
    ai_faction.companies.append(ai_company)

    # Place AI company on map
    assert game_state.map is not None
    tile = game_state.map.get_tile(25, 25)
    assert tile is not None
    tile.occupant = ai_company

    # Verify initial state
    assert ai_company in ai_faction.companies
    assert game_state.map.get_tile(25, 25) is not None
    assert game_state.map.get_tile(25, 25).occupant == ai_company  # type: ignore

    # Trigger combat
    trigger_combat(game_state, player_company, ai_company)

    # Process ticks until combat ends
    max_ticks = 20
    for _ in range(max_ticks):
        advance_tick(game_state)
        if len(game_state.active_combats) == 0:
            break  # Combat ended

    # Verify combat ended
    assert len(game_state.active_combats) == 0, "Combat should have ended"

    # Verify AI company was eliminated and removed
    assert (
        ai_company not in ai_faction.companies
    ), "Eliminated company should be removed from faction"

    tile = game_state.map.get_tile(25, 25)
    assert tile is not None
    assert tile.occupant is None, "Eliminated company should be removed from map"

    # Player company should still exist
    assert player_company in player_faction.companies


def test_us4_scenario_4_healing_in_zos_after_combat(game_state: GameState) -> None:
    """US4 Scenario 4: Damaged company heals in friendly ZoS after combat.

    Given: A company damaged in combat near a friendly settlement
    When: Combat ends and ticks pass
    Then: Company heals over time in the settlement's ZoS

    Note: Uses direct model access to create combat scenario and verify healing.
    """
    player_faction = game_state.factions[0]
    ai_faction = game_state.factions[1]

    # Build a player settlement to create a ZoS
    assert game_state.map is not None
    settlement = build_settlement(
        faction=player_faction,
        position=(20, 20),
        name="Player City",
        game_map=game_state.map,
    )
    player_faction.settlements.append(settlement)

    # Create player company near settlement (will be damaged)
    player_unit = Unit.from_config(
        UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=150,
            attack=15,
            defense=12,
            upkeep={},
        )
    )

    # Position company within ZoS of settlement (within 5 tiles)
    player_company = Company(
        id="player_company",
        position=(22, 22),  # Near settlement
        owner_id=player_faction.id,
        units=[player_unit],
    )

    # Create AI company for brief combat
    ai_unit = Unit.from_config(
        UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=80,
            attack=12,
            defense=8,
            upkeep={},
        )
    )

    ai_company = Company(
        id="ai_company",
        position=(24, 24),  # Close to player
        owner_id=ai_faction.id,
        units=[ai_unit],
    )

    # Add companies to factions
    player_faction.companies.append(player_company)
    ai_faction.companies.append(ai_company)

    # Place player company on map (needed for ZoS healing detection)
    tile = game_state.map.get_tile(22, 22)
    assert tile is not None
    tile.occupant = player_company

    # Trigger combat and process a few rounds to damage player
    trigger_combat(game_state, player_company, ai_company)

    # Process a few combat rounds
    for _ in range(3):
        advance_tick(game_state)

    # Record health after combat damage
    damaged_health = player_unit.health
    assert damaged_health < player_unit.max_health, "Player should be damaged from combat"

    # Manually end combat (or let AI be eliminated)
    game_state.active_combats.clear()
    ai_faction.companies.remove(ai_company)  # Remove AI to stop combat

    # Process ticks for healing (company is in ZoS of friendly settlement)
    healing_ticks = 10
    for _ in range(healing_ticks):
        advance_tick(game_state)

    # Verify healing occurred
    assert player_unit.health > damaged_health, "Company should heal in friendly ZoS after combat"

    # After enough ticks, should approach full health
    # (healing rate is 10 HP per tick, so after 10 ticks = 100 HP healed)
    expected_healed_health = min(player_unit.max_health, damaged_health + (healing_ticks * 10))
    assert (
        player_unit.health >= expected_healed_health - 10
    ), f"Expected healing to ~{expected_healed_health}, got {player_unit.health}"
