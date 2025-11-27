"""Unit tests for game state snapshot functionality."""

import json

from vibe_game.config.loader import ComponentConfig, UnitConfig
from vibe_game.game_loop.game_state import (
    GameState,
    get_game_state_snapshot,
    initialize_game,
)
from vibe_game.settlements.components import Component
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


class TestGetGameStateSnapshot:
    """Tests for get_game_state_snapshot() function."""

    def test_snapshot_includes_basic_game_info(self) -> None:
        """Snapshot includes tick count, mode, and seed."""
        game_state = initialize_game(seed=42)

        snapshot = get_game_state_snapshot(game_state)

        assert snapshot["tick_count"] == 0
        assert snapshot["tick_mode"] == "turn-based"
        assert snapshot["seed"] == 42

    def test_snapshot_includes_factions(self) -> None:
        """Snapshot includes all factions with basic info."""
        game_state = initialize_game(seed=42)

        snapshot = get_game_state_snapshot(game_state)

        assert len(snapshot["factions"]) == 2
        assert snapshot["factions"][0]["id"] == "player1"
        assert snapshot["factions"][0]["name"] == "Player"
        assert snapshot["factions"][0]["is_ai"] is False
        assert snapshot["factions"][1]["id"] == "ai1"
        assert snapshot["factions"][1]["name"] == "AI Opponent"
        assert snapshot["factions"][1]["is_ai"] is True

    def test_snapshot_includes_faction_resources(self) -> None:
        """Snapshot includes all faction resources."""
        game_state = initialize_game(seed=42)

        snapshot = get_game_state_snapshot(game_state)

        player_resources = snapshot["factions"][0]["resources"]
        assert "gold" in player_resources
        assert player_resources["gold"]["stockpile"] == 4000
        assert player_resources["gold"]["production_rate"] == 0
        assert player_resources["gold"]["consumption_rate"] == 0

    def test_snapshot_includes_settlements(self) -> None:
        """Snapshot includes settlements with components."""
        game_state = initialize_game(seed=42)
        faction = game_state.factions[0]

        # Create a settlement
        settlement = Settlement(
            id="test_settlement",
            name="Test City",
            position=(10, 10),
            owner=faction,
            upgrade_level=2,
        )
        faction.settlements.append(settlement)

        # Add a component
        component = Component.from_config(
            ComponentConfig(
                type="market",
                name="Market",
                cost_gold=100,
                production={"gold": 10},
                support_contribution=0,
            )
        )
        settlement.components.append(component)

        snapshot = get_game_state_snapshot(game_state)

        assert len(snapshot["factions"][0]["settlements"]) == 1
        settlement_data = snapshot["factions"][0]["settlements"][0]
        assert settlement_data["id"] == "test_settlement"
        assert settlement_data["name"] == "Test City"
        assert settlement_data["position"] == (10, 10)
        assert settlement_data["upgrade_level"] == 2
        assert len(settlement_data["components"]) == 1
        assert settlement_data["components"][0]["type"] == "market"

    def test_snapshot_includes_companies(self) -> None:
        """Snapshot includes companies with full unit composition."""
        game_state = initialize_game(seed=42)
        faction = game_state.factions[0]

        # Create a company
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=5,
                    upkeep={},
                )
            )
        ] + [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=50,
                    attack=5,
                    defense=3,
                    upkeep={},
                )
            )
            for _ in range(2)
        ]

        company = Company(
            id="test_company",
            position=(15, 15),
            owner_id=faction.id,
            units=units,
        )
        faction.companies.append(company)

        snapshot = get_game_state_snapshot(game_state)

        assert len(snapshot["factions"][0]["companies"]) == 1
        company_data = snapshot["factions"][0]["companies"][0]
        assert company_data["id"] == "test_company"
        assert company_data["position"] == (15, 15)
        assert len(company_data["units"]) == 3
        assert company_data["units"][0]["type"] == "swordsman"
        assert company_data["units"][1]["type"] == "swordsman"

    def test_snapshot_includes_map_dimensions(self) -> None:
        """Snapshot includes map dimensions."""
        game_state = initialize_game(seed=42)

        snapshot = get_game_state_snapshot(game_state)

        assert snapshot["map"] is not None
        assert snapshot["map"]["width"] == 50
        assert snapshot["map"]["height"] == 50

    def test_snapshot_is_json_serializable(self) -> None:
        """Snapshot can be serialized to JSON."""
        game_state = initialize_game(seed=42)

        snapshot = get_game_state_snapshot(game_state)

        # This should not raise an exception
        json_str = json.dumps(snapshot, indent=2)
        assert len(json_str) > 0

        # Should be able to parse back
        parsed = json.loads(json_str)
        assert parsed["tick_count"] == 0
        assert parsed["seed"] == 42

    def test_snapshot_with_empty_game_state(self) -> None:
        """Snapshot works with minimal game state."""
        game_state = GameState(
            tick_count=5,
            tick_mode="real-time",
            seed=None,
            factions=[],
            map=None,
            active_combats=[],
        )

        snapshot = get_game_state_snapshot(game_state)

        assert snapshot["tick_count"] == 5
        assert snapshot["tick_mode"] == "real-time"
        assert snapshot["seed"] is None
        assert len(snapshot["factions"]) == 0
        assert snapshot["map"] is None
        assert len(snapshot["active_combats"]) == 0

    def test_snapshot_includes_support_limits(self) -> None:
        """Snapshot includes faction support limits and usage."""
        game_state = initialize_game(seed=42)
        faction = game_state.factions[0]

        # Create settlement with barracks to increase support
        settlement = Settlement(
            id="test_settlement",
            name="Test City",
            position=(10, 10),
            owner=faction,
            upgrade_level=1,
        )
        barracks = Component.from_config(
            ComponentConfig(
                type="barracks",
                name="Barracks",
                cost_gold=100,
                production={},
                support_contribution=10,
            )
        )
        settlement.components.append(barracks)
        faction.settlements.append(settlement)

        snapshot = get_game_state_snapshot(game_state)

        faction_data = snapshot["factions"][0]
        assert faction_data["support_limit"] == 10  # Base 0 + barracks 10
        assert faction_data["support_used"] == 0
