"""Integration tests for game flow and tick advancement.

These tests verify game flow using GameInterface.
"""

from vibe_game.game_loop.game_state import create_test_scenario, initialize_game
from vibe_game.interface.game_interface import GameInterface


class TestAdvanceTick:
    """Tests for turn advancement via GameInterface."""

    def test_tick_advances_and_increments_count(self):
        """Test that tick advances and tick_count increments."""
        game_state = initialize_game(seed=42)
        interface = GameInterface(game_state)

        initial_tick = game_state.tick_count
        result = interface.end_turn()
        assert result.success

        assert game_state.tick_count == initial_tick + 1

    def test_economy_update_called_each_tick(self):
        """Test that economy update is called for all factions each tick."""
        # Create game state with faction
        game_state = initialize_game(seed=42)
        interface = GameInterface(game_state)

        # Set up economy (still need direct access for test setup)
        faction = game_state.factions[0]
        faction.resources["gold"].production_rate = 10
        faction.resources["gold"].consumption_rate = 0

        stats_before = interface.get_faction_stats(faction.id)
        initial_gold = next(r for r in stats_before.resources if r.name == "Gold").stockpile

        # Advance tick
        result = interface.end_turn()
        assert result.success

        # Gold should have increased
        stats_after = interface.get_faction_stats(faction.id)
        final_gold = next(r for r in stats_after.resources if r.name == "Gold").stockpile
        assert final_gold == initial_gold + 10

    def test_resource_accumulation_over_multiple_ticks(self):
        """Test that resources accumulate correctly over multiple ticks."""
        # Create game state with faction
        game_state = initialize_game(seed=42)
        interface = GameInterface(game_state)

        # Set up economy (still need direct access for test setup)
        faction = game_state.factions[0]
        faction.resources["gold"].production_rate = 20
        faction.resources["gold"].consumption_rate = 5

        stats_before = interface.get_faction_stats(faction.id)
        initial_gold = next(r for r in stats_before.resources if r.name == "Gold").stockpile

        # Advance 5 ticks
        for _ in range(5):
            result = interface.end_turn()
            assert result.success

        # Gold should have increased by (20 - 5) * 5 = 75
        stats_after = interface.get_faction_stats(faction.id)
        final_gold = next(r for r in stats_after.resources if r.name == "Gold").stockpile
        expected_gold = initial_gold + (20 - 5) * 5
        assert final_gold == expected_gold
        assert game_state.tick_count == 5

    def test_multiple_factions_updated_each_tick(self):
        """Test that all factions are updated each tick."""
        game_state = initialize_game(seed=42)
        interface = GameInterface(game_state)

        # Set up economy for both factions (still need direct access for test setup)
        faction1 = game_state.factions[0]
        faction2 = game_state.factions[1]
        faction1.resources["gold"].production_rate = 10
        faction2.resources["gold"].production_rate = 15

        stats1_before = interface.get_faction_stats(faction1.id)
        stats2_before = interface.get_faction_stats(faction2.id)
        initial_gold1 = next(r for r in stats1_before.resources if r.name == "Gold").stockpile
        initial_gold2 = next(r for r in stats2_before.resources if r.name == "Gold").stockpile

        # Advance tick
        result = interface.end_turn()
        assert result.success

        # Both factions should be updated
        stats1_after = interface.get_faction_stats(faction1.id)
        stats2_after = interface.get_faction_stats(faction2.id)
        final_gold1 = next(r for r in stats1_after.resources if r.name == "Gold").stockpile
        final_gold2 = next(r for r in stats2_after.resources if r.name == "Gold").stockpile

        assert final_gold1 == initial_gold1 + 10
        assert final_gold2 == initial_gold2 + 15


class TestGameFlowWithSettlements:
    """Integration tests for game flow with settlements and components."""

    def test_full_economy_cycle_with_settlement_and_components(self):
        """Test complete economy cycle: settlement, components, ticks."""
        # Initialize game
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        faction = game_state.factions[0]
        faction.resources["gold"].stockpile = 5000

        # Get existing settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = faction.settlements[0].id

        # Add components via interface
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="market",
        )
        assert result.success

        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )
        assert result.success

        # Verify setup through interface
        stats_before = interface.get_faction_stats(faction.id)
        assert stats_before.support_limit > 0
        gold_before_ticks = next(r for r in stats_before.resources if r.name == "Gold").stockpile

        # Advance multiple ticks
        for _ in range(10):
            result = interface.end_turn()
            assert result.success

        # Verify results
        assert game_state.tick_count == 10
        stats_after = interface.get_faction_stats(faction.id)
        final_gold = next(r for r in stats_after.resources if r.name == "Gold").stockpile

        # Gold should have increased
        assert final_gold > gold_before_ticks
