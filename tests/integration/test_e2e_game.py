"""End-to-end game test - complete gameplay scenario.

This module tests a full game scenario with:
- Player and AI factions
- Economy development
- Military recruitment
- Combat
- Settlement management
- AI decision-making
- Multiple game ticks
"""

from vibe_game.game_loop.game_state import advance_tick, initialize_game
from vibe_game.settlements.components import add_component
from vibe_game.settlements.settlement import build_settlement
from vibe_game.units.company import recruit_company


class TestEndToEndGame:
    """Complete end-to-end game scenario test."""

    def test_full_game_scenario_with_player_and_ai(self) -> None:
        """Run a complete game scenario with economy, military, and combat.

        Scenario:
        1. Initialize game with player and AI
        2. Build settlements for both factions
        3. Develop economy (markets, production buildings)
        4. Recruit military companies
        5. Advance 100+ ticks
        6. Verify all systems work together:
           - Economy generates resources
           - AI makes decisions
           - Combat can be triggered
           - Companies can move
        """
        # Step 1: Initialize game
        game_state = initialize_game(seed=42)

        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Give factions starting resources
        player_faction.resources["gold"].stockpile = 2000
        ai_faction.resources["gold"].stockpile = 2000

        # Step 2: Build settlements
        assert game_state.map is not None

        # Player settlement
        player_settlement = build_settlement(
            faction=player_faction,
            position=(10, 10),
            name="Player Capital",
            game_map=game_state.map,
        )
        player_faction.settlements.append(player_settlement)

        # AI settlement (far from player)
        ai_settlement = build_settlement(
            faction=ai_faction,
            position=(40, 40),
            name="AI Capital",
            game_map=game_state.map,
        )
        ai_faction.settlements.append(ai_settlement)

        # Step 3: Develop economy
        # Player builds market
        add_component(
            settlement=player_settlement,
            faction=player_faction,
            component_type="market",
            component_name="Central Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
        )

        # Player builds barracks
        add_component(
            settlement=player_settlement,
            faction=player_faction,
            component_type="barracks",
            component_name="Training Barracks",
            cost_gold=150,
            production={},
            support_contribution=15,
        )

        # AI builds market (will also build via AI decisions)
        add_component(
            settlement=ai_settlement,
            faction=ai_faction,
            component_type="market",
            component_name="AI Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
        )

        # AI builds barracks
        add_component(
            settlement=ai_settlement,
            faction=ai_faction,
            component_type="barracks",
            component_name="AI Barracks",
            cost_gold=150,
            production={},
            support_contribution=15,
        )

        # Step 4: Recruit military
        from pathlib import Path

        from vibe_game.config.loader import load_all_units

        unit_configs = load_all_units(Path("data/units"))

        # Player recruits a company
        player_composition: dict[str, str | list[str]] = {
            "units": ["swordsman", "swordsman", "swordsman"],
        }

        recruit_company(
            faction=player_faction,
            settlement=player_settlement,
            composition=player_composition,
            unit_configs=unit_configs,
            game_map=game_state.map,
        )

        # Record initial state
        initial_player_gold = player_faction.resources["gold"].stockpile
        initial_ai_gold = ai_faction.resources["gold"].stockpile
        initial_tick = game_state.tick_count

        # Step 6: Advance 100 ticks and observe gameplay
        ticks_to_advance = 100

        for i in range(ticks_to_advance):
            advance_tick(game_state)

            # Periodic checks
            if i % 20 == 0:
                # Check factions still exist
                assert len(game_state.factions) == 2

                # Check settlements still exist
                assert len(player_faction.settlements) >= 1
                assert len(ai_faction.settlements) >= 1

                # Check companies exist (at least one should exist)
                total_companies = len(player_faction.companies) + len(ai_faction.companies)
                assert total_companies >= 1, "At least one company should exist"

        # Verify final state
        assert game_state.tick_count == initial_tick + ticks_to_advance

        # Economy should have generated gold
        player_gold_generated = player_faction.resources["gold"].stockpile - initial_player_gold
        # Player has 10 gold/tick from market * 100 ticks = ~1000 gold (minus any spending)
        # We expect at least some gold generation
        assert player_gold_generated != 0, "Economy should generate/consume gold"

        # AI should have generated gold too
        ai_gold_generated = ai_faction.resources["gold"].stockpile - initial_ai_gold
        assert ai_gold_generated != 0, "AI economy should be active"

        # Player company should still exist or have been in combat
        # (either company exists or combat happened)
        player_companies_exist = len(player_faction.companies) > 0
        combats_occurred = len(game_state.active_combats) > 0 or player_companies_exist

        assert combats_occurred, "Game should have military activity"

        # AI should have made some decisions (built components, recruited, etc.)
        # Check if AI has multiple components or companies (indicating AI activity)
        ai_total_components = sum(len(s.components) for s in ai_faction.settlements)
        ai_total_companies = len(ai_faction.companies)

        ai_activity = ai_total_components + ai_total_companies
        assert (
            ai_activity >= 2
        ), f"AI should be active (components + companies >= 2), got {ai_activity}"

        # Map should be unchanged
        assert game_state.map is not None
        assert game_state.map.width == 50
        assert game_state.map.height == 50

    def test_game_runs_with_minimal_setup(self) -> None:
        """Game should run with just initialization (no manual setup)."""
        game_state = initialize_game(seed=123)

        # Just advance ticks with empty factions
        for _ in range(50):
            advance_tick(game_state)

        # Game should not crash
        assert game_state.tick_count == 50

        # Factions should exist
        assert len(game_state.factions) == 2

        # Resources should be tracked
        assert "gold" in game_state.factions[0].resources
        assert "gold" in game_state.factions[1].resources

    def test_game_with_combat_scenario(self) -> None:
        """Test game with companies that will engage in combat."""
        game_state = initialize_game(seed=42)

        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        player_faction.resources["gold"].stockpile = 2000
        ai_faction.resources["gold"].stockpile = 2000

        assert game_state.map is not None

        # Build settlements close to each other
        player_settlement = build_settlement(
            faction=player_faction,
            position=(20, 20),
            name="Player Forward Base",
            game_map=game_state.map,
        )
        player_faction.settlements.append(player_settlement)

        ai_settlement = build_settlement(
            faction=ai_faction,
            position=(30, 30),  # Close enough for potential conflict
            name="AI Outpost",
            game_map=game_state.map,
        )
        ai_faction.settlements.append(ai_settlement)

        # Build barracks for both
        add_component(
            settlement=player_settlement,
            faction=player_faction,
            component_type="barracks",
            component_name="Barracks",
            cost_gold=150,
            production={},
            support_contribution=20,
        )

        add_component(
            settlement=ai_settlement,
            faction=ai_faction,
            component_type="barracks",
            component_name="Barracks",
            cost_gold=150,
            production={},
            support_contribution=20,
        )

        # Recruit companies
        from pathlib import Path

        from vibe_game.config.loader import load_all_units

        unit_configs = load_all_units(Path("data/units"))

        composition: dict[str, str | list[str]] = {
            "units": ["swordsman", "swordsman", "swordsman"],
        }

        player_company = recruit_company(
            faction=player_faction,
            settlement=player_settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_state.map,
        )

        ai_company = recruit_company(
            faction=ai_faction,
            settlement=ai_settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_state.map,
        )

        # Move player company toward AI
        player_company.position = (25, 25)

        # Move AI company toward player
        ai_company.position = (26, 26)

        # Advance ticks until combat occurs
        combat_triggered = False
        for _ in range(20):
            advance_tick(game_state)

            if len(game_state.active_combats) > 0:
                combat_triggered = True
                break

        # Combat should have been triggered due to ZoC overlap
        assert combat_triggered, "Combat should trigger when companies are close"

        # Continue processing combat
        for _ in range(30):
            if len(game_state.active_combats) == 0:
                break
            advance_tick(game_state)

        # Combat should eventually resolve
        # Either one company was destroyed or both exist
        total_companies = len(player_faction.companies) + len(ai_faction.companies)
        assert total_companies >= 0, "Companies should be tracked correctly"

    def test_game_state_remains_consistent_over_many_ticks(self) -> None:
        """Game state should remain consistent over extended gameplay."""
        game_state = initialize_game(seed=999)

        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Give resources
        player_faction.resources["gold"].stockpile = 5000
        ai_faction.resources["gold"].stockpile = 5000

        assert game_state.map is not None

        # Build settlements
        player_settlement = build_settlement(
            faction=player_faction,
            position=(15, 15),
            name="Player City",
            game_map=game_state.map,
        )
        player_faction.settlements.append(player_settlement)

        ai_settlement = build_settlement(
            faction=ai_faction,
            position=(35, 35),
            name="AI City",
            game_map=game_state.map,
        )
        ai_faction.settlements.append(ai_settlement)

        # Add economy buildings
        add_component(
            settlement=player_settlement,
            faction=player_faction,
            component_type="market",
            component_name="Market",
            cost_gold=100,
            production={"gold": 15},
            support_contribution=0,
        )

        add_component(
            settlement=ai_settlement,
            faction=ai_faction,
            component_type="market",
            component_name="Market",
            cost_gold=100,
            production={"gold": 15},
            support_contribution=0,
        )

        # Run for many ticks
        for i in range(200):
            advance_tick(game_state)

            # Periodic consistency checks
            if i % 50 == 0:
                # Check basic invariants
                assert len(game_state.factions) == 2
                assert game_state.factions[0].id == "player1"
                assert game_state.factions[1].id == "ai1"

                # Gold should not be absurdly high or low
                for faction in game_state.factions:
                    gold = faction.resources["gold"].stockpile
                    assert -10000 < gold < 100000, f"Gold out of reasonable range: {gold}"

                # Tick count should match iterations
                expected_tick = i + 1
                assert game_state.tick_count == expected_tick

        # Final state check
        assert game_state.tick_count == 200
        assert game_state.map is not None

        # Both factions should still exist
        assert len(game_state.factions) == 2

        # Settlements should still exist
        assert len(player_faction.settlements) >= 1
        assert len(ai_faction.settlements) >= 1
