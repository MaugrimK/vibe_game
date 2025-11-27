"""Performance benchmarks for the Vibe Game game.

This module tests performance requirements from the specification:
- SC-004: Combat resolution should complete within 5 seconds
- SC-006: 50x50 map with 10+ settlements should show no degradation
"""

import time
from pathlib import Path

from vibe_game.combat.combat import trigger_combat
from vibe_game.config.loader import UnitConfig, load_all_units
from vibe_game.game_loop.game_state import advance_tick, initialize_game
from vibe_game.settlements.components import add_component
from vibe_game.settlements.settlement import build_settlement
from vibe_game.units.company import Company, recruit_company
from vibe_game.units.unit import Unit


class TestCombatPerformance:
    """Test combat resolution performance (SC-004)."""

    def test_combat_completes_within_5_seconds(self) -> None:
        """Combat between two companies should resolve within 5 seconds.

        Requirement: SC-004 - Combat resolution < 5 seconds
        """
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create two companies with moderate strength
        player_first_unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=150,
                attack=20,
                defense=15,
                upkeep={},
            )
        )

        player_front_line = [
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
            for _ in range(4)
        ]

        player_company = Company(
            id="player_company",
            position=(25, 25),
            owner_id=player_faction.id,
            units=[player_first_unit] + player_front_line,
        )
        player_faction.companies.append(player_company)

        # AI company
        ai_first_unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Enemy Swordsman",
                category="infantry",
                max_health=150,
                attack=20,
                defense=15,
                upkeep={},
            )
        )

        ai_front_line = [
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
            for _ in range(4)
        ]

        ai_company = Company(
            id="ai_company",
            position=(27, 27),
            owner_id=ai_faction.id,
            units=[ai_first_unit] + ai_front_line,
        )
        ai_faction.companies.append(ai_company)

        # Trigger combat and measure resolution time
        start_time = time.time()

        trigger_combat(game_state, player_company, ai_company)

        # Process combat until it ends
        max_rounds = 1000  # Safety limit
        for _ in range(max_rounds):
            if len(game_state.active_combats) == 0:
                break
            advance_tick(game_state)

        end_time = time.time()
        elapsed_time = end_time - start_time

        # Verify combat completed
        assert len(game_state.active_combats) == 0, "Combat should have ended"

        # Performance requirement: < 5 seconds
        assert elapsed_time < 5.0, f"Combat took {elapsed_time:.2f}s, should be < 5s (SC-004)"

        print(f"✓ Combat completed in {elapsed_time:.2f}s")

    def test_multiple_combats_performance(self) -> None:
        """Multiple simultaneous combats should resolve efficiently."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create 5 pairs of combatants
        num_pairs = 5

        for i in range(num_pairs):
            # Player company
            player_company = Company(
                id=f"player_{i}",
                position=(20 + i * 5, 20),
                owner_id=player_faction.id,
                units=[
                    Unit.from_config(
                        UnitConfig(
                            type="swordsman",
                            name="Swordsman",
                            category="infantry",
                            max_health=150,
                            attack=20,
                            defense=15,
                            upkeep={},
                        )
                    )
                ],
            )
            player_faction.companies.append(player_company)

            # AI company
            ai_company = Company(
                id=f"ai_{i}",
                position=(22 + i * 5, 22),
                owner_id=ai_faction.id,
                units=[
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
                ],
            )
            ai_faction.companies.append(ai_company)

            # Trigger combat
            trigger_combat(game_state, player_company, ai_company)

        # Measure resolution time
        start_time = time.time()

        max_rounds = 1000
        for _ in range(max_rounds):
            if len(game_state.active_combats) == 0:
                break
            advance_tick(game_state)

        end_time = time.time()
        elapsed_time = end_time - start_time

        # All combats should be resolved
        assert len(game_state.active_combats) == 0

        # Should complete reasonably fast (< 10s for 5 combats)
        assert (
            elapsed_time < 10.0
        ), f"5 simultaneous combats took {elapsed_time:.2f}s, should be < 10s"

        print(f"✓ 5 simultaneous combats completed in {elapsed_time:.2f}s")


class TestMapPerformance:
    """Test large map performance (SC-006)."""

    def test_50x50_map_with_many_settlements_no_degradation(self) -> None:
        """Game should handle 50x50 map with 10+ settlements without degradation.

        Requirement: SC-006 - No degradation with 50x50 map + 10 settlements
        """
        game_state = initialize_game(seed=999)

        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        player_faction.resources["gold"].stockpile = 10000
        ai_faction.resources["gold"].stockpile = 10000

        assert game_state.map is not None
        assert game_state.map.width == 50
        assert game_state.map.height == 50

        # Create 6 player settlements and 6 AI settlements (12 total)
        settlement_positions = [
            (10, 10),
            (10, 30),
            (10, 45),
            (30, 10),
            (30, 30),
            (30, 45),
        ]

        for i, pos in enumerate(settlement_positions):
            # Player settlement
            player_settlement = build_settlement(
                faction=player_faction,
                position=pos,
                name=f"Player City {i + 1}",
                game_map=game_state.map,
            )
            player_faction.settlements.append(player_settlement)

            # Add market to settlement
            add_component(
                settlement=player_settlement,
                faction=player_faction,
                component_type="market",
                component_name="Market",
                cost_gold=100,
                production={"gold": 10},
                support_contribution=0,
            )

            # AI settlement (offset position)
            ai_pos = (pos[0] + 5, pos[1] + 5)
            if ai_pos[0] < 50 and ai_pos[1] < 50:  # Ensure within bounds
                ai_settlement = build_settlement(
                    faction=ai_faction,
                    position=ai_pos,
                    name=f"AI City {i + 1}",
                    game_map=game_state.map,
                )
                ai_faction.settlements.append(ai_settlement)

                add_component(
                    settlement=ai_settlement,
                    faction=ai_faction,
                    component_type="market",
                    component_name="Market",
                    cost_gold=100,
                    production={"gold": 10},
                    support_contribution=0,
                )

        # Verify we have at least 10 settlements
        total_settlements = len(player_faction.settlements) + len(ai_faction.settlements)
        assert total_settlements >= 10, f"Should have 10+ settlements, got {total_settlements}"

        # Disable AI for this test to avoid settlement conflicts
        for faction in game_state.factions:
            faction.is_ai = False

        # Measure time for 100 ticks
        start_time = time.time()

        for _ in range(100):
            advance_tick(game_state)

        end_time = time.time()
        elapsed_time = end_time - start_time

        # Calculate average tick time
        avg_tick_time = elapsed_time / 100

        # Performance requirement: Should complete in reasonable time
        # Aiming for < 2 seconds total for 100 ticks (20ms per tick)
        assert elapsed_time < 2.0, (
            f"100 ticks took {elapsed_time:.2f}s with {total_settlements} "
            f"settlements, should be < 2s (SC-006)"
        )

        print(f"✓ 100 ticks with {total_settlements} settlements: {elapsed_time:.2f}s")
        print(f"  Average: {avg_tick_time * 1000:.2f}ms per tick")

    def test_tick_performance_scales_linearly(self) -> None:
        """Verify tick processing time scales linearly with entities."""
        results = []

        # Test with increasing numbers of settlements
        for num_settlements in [2, 5, 10]:
            game_state = initialize_game(seed=123)
            player_faction = game_state.factions[0]
            player_faction.resources["gold"].stockpile = 10000

            assert game_state.map is not None

            # Create settlements
            for i in range(num_settlements):
                x = 10 + (i % 5) * 8
                y = 10 + (i // 5) * 8
                if x < 50 and y < 50:
                    settlement = build_settlement(
                        faction=player_faction,
                        position=(x, y),
                        name=f"City {i + 1}",
                        game_map=game_state.map,
                    )
                    player_faction.settlements.append(settlement)

                    # Add a market
                    add_component(
                        settlement=settlement,
                        faction=player_faction,
                        component_type="market",
                        component_name="Market",
                        cost_gold=100,
                        production={"gold": 5},
                        support_contribution=0,
                    )

            # Measure time for 50 ticks
            start_time = time.time()

            for _ in range(50):
                advance_tick(game_state)

            end_time = time.time()
            elapsed_time = end_time - start_time
            avg_tick_time = elapsed_time / 50

            results.append((num_settlements, avg_tick_time))
            print(f"✓ {num_settlements} settlements: {avg_tick_time * 1000:.2f}ms per tick")

        # Verify reasonable scaling
        # From 2 to 10 settlements (5x increase), time should not increase more than 10x
        time_ratio = results[-1][1] / results[0][1]
        assert (
            time_ratio < 10.0
        ), f"Performance degraded {time_ratio:.1f}x from 2 to 10 settlements, should be < 10x"


class TestMemoryPerformance:
    """Test memory efficiency."""

    def test_game_state_serialization_performance(self) -> None:
        """Game state snapshot should be fast."""
        from vibe_game.game_loop.game_state import get_game_state_snapshot

        # Create a game with moderate complexity
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 5000

        assert game_state.map is not None

        # Add 5 settlements
        for i in range(5):
            settlement = build_settlement(
                faction=player_faction,
                position=(10 + i * 8, 10),
                name=f"City {i + 1}",
                game_map=game_state.map,
            )
            player_faction.settlements.append(settlement)

        # Add some companies
        unit_configs = load_all_units(Path("data/units"))
        for _ in range(3):
            if player_faction.settlements:
                settlement = player_faction.settlements[0]
                add_component(
                    settlement=settlement,
                    faction=player_faction,
                    component_type="barracks",
                    component_name="Barracks",
                    cost_gold=150,
                    production={},
                    support_contribution=20,
                )

                composition: dict[str, str | list[str]] = {
                    "units": ["swordsman", "swordsman", "swordsman"],
                }

                recruit_company(
                    faction=player_faction,
                    settlement=settlement,
                    composition=composition,
                    unit_configs=unit_configs,
                    game_map=game_state.map,
                )
                break

        # Measure snapshot time
        start_time = time.time()

        for _ in range(100):
            get_game_state_snapshot(game_state)

        end_time = time.time()
        elapsed_time = end_time - start_time
        avg_time = elapsed_time / 100

        # Should be very fast (< 100ms for 100 snapshots = 1ms per snapshot)
        assert (
            elapsed_time < 0.1
        ), f"100 snapshots took {elapsed_time * 1000:.2f}ms, should be < 100ms"

        print(f"✓ Snapshot performance: {avg_time * 1000:.3f}ms per snapshot")
        print(f"  Total for 100 snapshots: {elapsed_time * 1000:.2f}ms")
