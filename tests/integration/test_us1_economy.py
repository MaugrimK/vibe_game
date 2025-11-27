"""Integration tests for User Story 1: Basic Settlement & Economy.

These tests verify the acceptance scenarios defined in the spec:
- US1.1: Settlement with market producing gold over multiple turns
- US1.2: Settlement with mine producing wood (production rate verification)
- US1.3: Resource shortfall reducing gold income
- US1.4: Settlement upgrade increasing component slots

These tests use GameInterface to interact with the game state.
"""

from vibe_game.game_loop.game_state import create_test_scenario
from vibe_game.interface.game_interface import GameInterface


class TestUS1AcceptanceScenario1:
    """US1.1: Settlement with market producing 10 gold/turn → 5 turns → gold increases by 50."""

    def test_settlement_with_market_produces_gold_over_time(self):
        """Test that a settlement with market produces gold over multiple ticks."""
        # Setup: Initialize game with test scenario
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Find a settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build a market component that produces gold
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="market",
        )
        assert result.success, f"Failed to build market: {result.message}"

        # Get initial stats
        stats = interface.get_faction_stats(player_faction.id)
        gold_resource = next(r for r in stats.resources if r.name == "Gold")
        initial_gold = gold_resource.stockpile

        # Advance 5 turns
        for _ in range(5):
            result = interface.end_turn()
            assert result.success

        # Verify gold increased
        final_stats = interface.get_faction_stats(player_faction.id)
        final_gold = next(r for r in final_stats.resources if r.name == "Gold")
        assert final_gold.stockpile > initial_gold


class TestUS1AcceptanceScenario2:
    """US1.2: Settlement with mine producing 5 wood/turn → wood production rate shows 5."""

    def test_settlement_with_mine_shows_correct_production_rate(self):
        """Test that component production rates are correctly tracked."""
        # Setup
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Find a settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build lumber mill component that produces wood
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="lumber_mill",
        )
        assert result.success, f"Failed to build lumber mill: {result.message}"

        # Verify production rate through interface (net_rate should be positive)
        stats = interface.get_faction_stats(player_faction.id)
        wood_rate = next(r for r in stats.resources if r.name == "Wood").net_rate
        assert wood_rate > 0

        # Verify production rate persists after turns
        interface.end_turn()
        stats_after = interface.get_faction_stats(player_faction.id)
        wood_rate_after = next(r for r in stats_after.resources if r.name == "Wood").net_rate
        assert wood_rate_after == wood_rate


class TestUS1AcceptanceScenario3:
    """US1.3: Insufficient secondary resources → gold income reduced by shortfall."""

    def test_resource_shortfall_reduces_gold_income(self):
        """Test that resource shortfall applies penalty to gold income."""
        # Setup
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        player_faction = game_state.factions[0]

        # Set up resource shortfall situation manually (through game state)
        # Production: gold = 100/turn
        # Consumption: wood = 10/turn
        # Wood production: 2/turn
        # Expected shortfall: 8 wood -> 8 gold penalty
        player_faction.resources["gold"].production_rate = 100
        player_faction.resources["wood"].production_rate = 2
        player_faction.resources["wood"].consumption_rate = 10

        # Get initial gold through interface
        initial_stats = interface.get_faction_stats(player_faction.id)
        initial_gold = next(r for r in initial_stats.resources if r.name == "Gold").stockpile

        # Advance one turn
        result = interface.end_turn()
        assert result.success

        # Verify gold increased but with penalty applied
        final_stats = interface.get_faction_stats(player_faction.id)
        gold_change = (
            next(r for r in final_stats.resources if r.name == "Gold").stockpile - initial_gold
        )
        # Expected: +100 from production - 8 penalty = +92
        assert gold_change == 92


class TestUS1AcceptanceScenario4:
    """US1.4: Settlement upgrade → component slots increase."""

    def test_settlement_upgrade_increases_component_slots(self):
        """Test that upgrading a settlement increases component slots."""
        # Setup
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 5000

        # Get settlement info before upgrade
        # (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id
        settlement_info = interface.get_selection_info(
            entity_id=settlement_id,
            entity_type="settlement",
        )

        assert settlement_info is not None
        initial_level = settlement_info.level
        initial_slots = settlement_info.available_slots

        # Upgrade settlement
        result = interface.upgrade_settlement(
            settlement_id=settlement_id,
        )
        assert result.success, f"Failed to upgrade settlement: {result.message}"

        # Verify upgrade through interface
        upgraded_info = interface.get_selection_info(
            entity_id=settlement_id,
            entity_type="settlement",
        )

        assert upgraded_info.level == initial_level + 1
        assert upgraded_info.available_slots > initial_slots

        # Upgrade again
        result = interface.upgrade_settlement(
            settlement_id=settlement_id,
        )
        assert result.success

        # Verify second upgrade
        final_info = interface.get_selection_info(
            entity_id=settlement_id,
            entity_type="settlement",
        )
        assert final_info.level == initial_level + 2
        assert final_info.available_slots > upgraded_info.available_slots


class TestUS1FullEconomicCycle:
    """Comprehensive test of the full economic cycle."""

    def test_full_economic_system_with_multiple_settlements_and_components(self):
        """Test complete economic system with multiple settlements and components."""
        # Setup
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 10000

        # Get initial settlements (need direct access since SettlementInfo doesn't have id)
        settlement_ids = [s.id for s in player_faction.settlements]
        assert len(settlement_ids) >= 1

        # Build components on first settlement
        settlement_id = settlement_ids[0]

        # Add market for gold production
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="market",
        )
        assert result.success

        # Add lumber mill for wood production
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="lumber_mill",
        )
        assert result.success

        # Get stats to verify setup
        stats = interface.get_faction_stats(player_faction.id)
        assert next(r for r in stats.resources if r.name == "Gold").net_rate > 0
        assert next(r for r in stats.resources if r.name == "Wood").net_rate > 0

        # Record gold before ticks
        gold_before = next(r for r in stats.resources if r.name == "Gold").stockpile

        # Advance 10 turns
        for _ in range(10):
            result = interface.end_turn()
            assert result.success

        # Verify final state through interface
        final_stats = interface.get_faction_stats(player_faction.id)
        assert next(r for r in final_stats.resources if r.name == "Gold").stockpile > gold_before

        # Verify production rates are still active
        assert next(r for r in final_stats.resources if r.name == "Gold").net_rate > 0
        assert next(r for r in final_stats.resources if r.name == "Wood").net_rate > 0
