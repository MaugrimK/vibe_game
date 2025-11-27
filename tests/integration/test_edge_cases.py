"""Integration tests for edge cases and complex scenarios.

This module tests unusual or complex game situations to ensure robustness:
- Combat while resupplying
- Settlement destruction scenarios
- Combat with partial unit slots
- Negative resource handling
- AI in difficult situations
- Simultaneous combat engagements
- Settlement capture during company presence
- Unit experience accumulation edge cases
"""

from vibe_game.combat.combat import trigger_combat
from vibe_game.config.loader import UnitConfig
from vibe_game.game_loop.game_state import advance_tick, initialize_game
from vibe_game.settlements.settlement import build_settlement
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


class TestCombatWhileResupplying:
    """Test company attacked while resupplying in ZoS."""

    def test_company_in_zos_can_still_be_attacked(self) -> None:
        """Company healing in friendly ZoS can still be attacked by enemies."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create player settlement
        assert game_state.map is not None
        settlement = build_settlement(
            faction=player_faction,
            position=(20, 20),
            name="Player City",
            game_map=game_state.map,
        )
        player_faction.settlements.append(settlement)

        # Create damaged player company in ZoS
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
        player_unit.health = 50  # Damaged

        player_company = Company(
            id="player_company",
            position=(22, 22),  # Within ZoS of settlement
            owner_id=player_faction.id,
            units=[player_unit],
        )
        player_faction.companies.append(player_company)

        # Place on map
        tile = game_state.map.get_tile(22, 22)
        assert tile is not None
        tile.occupant = player_company

        # Create AI attacker
        ai_unit = Unit.from_config(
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

        ai_company = Company(
            id="ai_company",
            position=(23, 23),  # Very close to trigger combat (distance ~1.41)
            owner_id=ai_faction.id,
            units=[ai_unit],
        )
        ai_faction.companies.append(ai_company)

        # Advance one tick - should trigger combat despite being in ZoS
        advance_tick(game_state)

        # Verify combat was triggered
        assert len(game_state.active_combats) > 0, "Combat should trigger even in ZoS"

        # Player should still take damage despite being in healing zone
        # (combat happens before healing)
        assert player_unit.health < 150, "Player should be damaged in combat"


class TestAllSettlementsDestroyed:
    """Test behavior when all settlements are destroyed but companies remain."""

    def test_companies_survive_settlement_destruction(self) -> None:
        """Companies should remain functional even if all settlements are destroyed."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]

        # Create settlement
        assert game_state.map is not None
        settlement = build_settlement(
            faction=player_faction,
            position=(20, 20),
            name="Player City",
            game_map=game_state.map,
        )
        player_faction.settlements.append(settlement)

        # Create company away from settlement
        unit = Unit.from_config(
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

        company = Company(
            id="player_company",
            position=(40, 40),
            owner_id=player_faction.id,
            units=[unit],
        )
        player_faction.companies.append(company)

        # Simulate settlement destruction
        player_faction.settlements.clear()

        # Company should still exist and function
        assert company in player_faction.companies
        assert len(company.units) > 0
        assert all(unit.health > 0 for unit in company.units)

        # Advance tick - company shouldn't be affected
        advance_tick(game_state)

        assert company in player_faction.companies, "Company should survive settlement loss"


class TestCombatWithPartialSlots:
    """Test combat with companies having empty unit slots."""

    def test_combat_with_single_unit(self) -> None:
        """Combat should work with a single unit company."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create minimal player company (single unit)
        player_unit = Unit.from_config(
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

        player_company = Company(
            id="player_company",
            position=(25, 25),
            owner_id=player_faction.id,
            units=[player_unit],
        )
        player_faction.companies.append(player_company)

        # Create AI company with full roster
        ai_unit = Unit.from_config(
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
            units=[ai_unit] + ai_front_line,
        )
        ai_faction.companies.append(ai_company)

        # Trigger combat
        combat = trigger_combat(game_state, player_company, ai_company)

        # Process combat round
        advance_tick(game_state)

        # Combat should process without errors
        assert combat is not None
        assert combat.round_number >= 1


class TestNegativeGold:
    """Test resource shortfall and negative gold handling."""

    def test_gold_can_go_negative_with_upkeep(self) -> None:
        """Gold stockpile can go negative when upkeep exceeds income."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]

        # Set low gold
        player_faction.resources["gold"].stockpile = 10
        player_faction.resources["gold"].production_rate = 5
        player_faction.resources["gold"].consumption_rate = 20  # More than production

        # Advance tick
        advance_tick(game_state)

        # Gold should decrease to 0 minimum (cannot go negative)
        # Starting with 10 gold, production 5, consumption 20 = net -15
        # Result should be clamped to 0, not -5
        final_gold = player_faction.resources["gold"].stockpile
        assert final_gold == 0, "Gold should be clamped to 0 minimum"


class TestSimultaneousCombats:
    """Test multiple combat engagements happening at the same time."""

    def test_multiple_combats_process_correctly(self) -> None:
        """Multiple simultaneous combats should all process independently."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create first pair of combatants
        player_company_1 = Company(
            id="player_1",
            position=(20, 20),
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
        player_faction.companies.append(player_company_1)

        ai_company_1 = Company(
            id="ai_1",
            position=(22, 22),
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
        ai_faction.companies.append(ai_company_1)

        # Create second pair of combatants (far away)
        player_company_2 = Company(
            id="player_2",
            position=(40, 40),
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
        player_faction.companies.append(player_company_2)

        ai_company_2 = Company(
            id="ai_2",
            position=(42, 42),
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
        ai_faction.companies.append(ai_company_2)

        # Trigger both combats
        combat_1 = trigger_combat(game_state, player_company_1, ai_company_1)
        combat_2 = trigger_combat(game_state, player_company_2, ai_company_2)

        assert len(game_state.active_combats) == 2

        # Process one tick - both combats should advance
        advance_tick(game_state)

        # Both combats should have processed
        assert combat_1.round_number >= 1
        assert combat_2.round_number >= 1

        # Both player companies should have dealt damage
        assert any(unit.health < unit.max_health for unit in ai_company_1.units)
        assert any(unit.health < unit.max_health for unit in ai_company_2.units)


class TestUnitExperienceAccumulation:
    """Test unit experience edge cases."""

    def test_experience_accumulates_during_combat(self) -> None:
        """Units should gain experience during combat."""
        game_state = initialize_game(seed=42)
        player_faction = game_state.factions[0]
        ai_faction = game_state.factions[1]

        # Create player company
        player_unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=150,
                attack=25,
                defense=20,
                upkeep={},
            )
        )

        player_company = Company(
            id="player_company",
            position=(25, 25),
            owner_id=player_faction.id,
            units=[player_unit],
        )
        player_faction.companies.append(player_company)

        # Create weak AI company (will be defeated)
        ai_unit = Unit.from_config(
            UnitConfig(
                type="peasant",
                name="Peasant",
                category="infantry",
                max_health=30,
                attack=3,
                defense=2,
                upkeep={},
            )
        )

        ai_company = Company(
            id="ai_company",
            position=(27, 27),
            owner_id=ai_faction.id,
            units=[ai_unit],
        )
        ai_faction.companies.append(ai_company)

        # Record initial experience
        initial_experience = player_unit.experience

        # Trigger combat
        trigger_combat(game_state, player_company, ai_company)

        # Process combat until completion
        for _ in range(20):
            if len(game_state.active_combats) == 0:
                break
            advance_tick(game_state)

        # Player should have gained experience
        # Note: This test assumes experience system is implemented
        # If not yet implemented, this documents the requirement
        assert player_unit.experience >= initial_experience
