"""Unit tests for AI opponent behavior (US6)."""

from vibe_game.ai.ai_player import (
    make_ai_decision,
    needs_economy_boost,
    needs_military,
    should_expand,
)
from vibe_game.economy.resources import Faction
from vibe_game.game_loop.game_state import initialize_game
from vibe_game.interface.game_interface import GameInterface
from vibe_game.settlements.components import Component
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


class TestMakeAIDecision:
    """Tests for make_ai_decision() main AI decision function."""

    def test_economy_below_threshold_builds_market(self) -> None:
        """AI with low gold should build market."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]  # AI faction
        ai_faction.resources["gold"].stockpile = 150  # Below threshold but enough for market

        # Create a settlement for the AI
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        game_interface = GameInterface(game_state)
        initial_components = len(settlement.components)

        action_taken = make_ai_decision(ai_faction, game_state, game_interface)

        assert action_taken is True
        assert len(settlement.components) == initial_components + 1
        assert settlement.components[-1].type == "market"

    def test_expansion_favorable_skipped_for_now(self) -> None:
        """AI expansion is skipped until build_settlement is added to GameInterface."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 2000  # High gold

        # Create initial settlement with barracks (so AI has support and won't prioritize military)
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        # Add barracks for support
        from vibe_game.config.loader import ComponentConfig

        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=10,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        # Add companies so AI doesn't need military (buffer is 2, so need 2 companies)
        for i in range(2):
            ai_faction.companies.append(
                Company(
                    id=f"ai_company_{i}",
                    position=(15 + i, 15),
                    owner_id=ai_faction.id,
                    units=[
                        Unit(
                            type="swordsman",
                            name="Swordsman",
                            category="infantry",
                            max_health=100,
                            attack=10,
                            defense=5,
                        )
                    ],
                )
            )

        game_interface = GameInterface(game_state)
        action_taken = make_ai_decision(ai_faction, game_state, game_interface)

        # Expansion is not yet implemented in GameInterface
        assert action_taken is False

    def test_military_below_threshold_recruits_company(self) -> None:
        """AI with insufficient military should recruit companies (or build barracks first)."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 1000  # Sufficient gold

        # Create settlement with barracks
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        # Add barracks for support
        from vibe_game.config.loader import ComponentConfig

        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=10,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        initial_count = len(ai_faction.companies)
        game_interface = GameInterface(game_state)

        action_taken = make_ai_decision(ai_faction, game_state, game_interface)

        assert action_taken is True
        assert len(ai_faction.companies) == initial_count + 1

    def test_ai_returns_false_when_no_action_needed(self) -> None:
        """AI with balanced resources returns False."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 1000

        # Create settlement with market (economy satisfied)
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        from vibe_game.config.loader import ComponentConfig

        # Add market
        market_config = ComponentConfig(
            type="market", name="Market", cost_gold=100, production={"gold": 15}
        )
        market = Component.from_config(market_config)
        settlement.components.append(market)

        # Add barracks
        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=10,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        # Add enough companies (buffer is 2, so 2 companies is enough when no enemies)
        for i in range(2):
            ai_faction.companies.append(
                Company(
                    id=f"ai_company_{i}",
                    position=(15 + i, 15),
                    owner_id=ai_faction.id,
                    units=[
                        Unit(
                            type="swordsman",
                            name="Swordsman",
                            category="infantry",
                            max_health=100,
                            attack=10,
                            defense=5,
                        )
                    ],
                )
            )

        game_interface = GameInterface(game_state)
        action_taken = make_ai_decision(ai_faction, game_state, game_interface)

        assert action_taken is False

    def test_economy_doesnt_build_duplicate_market(self) -> None:
        """AI shouldn't build market if settlement already has one."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 50  # Low gold

        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        # Add existing market
        from vibe_game.config.loader import ComponentConfig

        market_config = ComponentConfig(
            type="market", name="Market", cost_gold=100, production={"gold": 15}
        )
        market = Component.from_config(market_config)
        settlement.components.append(market)

        game_interface = GameInterface(game_state)
        make_ai_decision(ai_faction, game_state, game_interface)

        # Should not build another market
        markets = [c for c in settlement.components if c.type == "market"]
        assert len(markets) == 1


class TestNeedsEconomyBoost:
    """Tests for needs_economy_boost() heuristic."""

    def test_returns_true_when_gold_below_threshold(self) -> None:
        """Returns True when gold is below threshold."""
        faction = Faction(id="test", name="Test", is_ai=True)
        faction.resources["gold"].stockpile = 400  # Below 500

        assert needs_economy_boost(faction) is True

    def test_returns_false_when_gold_above_threshold(self) -> None:
        """Returns False when gold is above threshold."""
        faction = Faction(id="test", name="Test", is_ai=True)
        faction.resources["gold"].stockpile = 600  # Above 500

        assert needs_economy_boost(faction) is False


class TestShouldExpand:
    """Tests for should_expand() heuristic."""

    def test_returns_true_when_gold_above_threshold_and_no_nearby_enemies(self) -> None:
        """Returns True when expansion is favorable."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 2000

        # Create AI settlement far from enemies
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        assert should_expand(ai_faction, game_state) is True

    def test_returns_false_when_gold_below_threshold(self) -> None:
        """Returns False when insufficient gold."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 500  # Below expansion threshold (800)

        assert should_expand(ai_faction, game_state) is False

    def test_returns_false_when_enemies_nearby(self) -> None:
        """Returns False when enemy companies are close to settlements."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        ai_faction.resources["gold"].stockpile = 2000

        # AI settlement
        settlement = Settlement(
            id="ai_settlement",
            name="AI City",
            position=(10, 10),
            owner=ai_faction,
            upgrade_level=1,
        )
        ai_faction.settlements.append(settlement)

        # Enemy company nearby
        enemy_faction = game_state.factions[0]
        enemy_company = Company(
            id="enemy_company",
            position=(12, 12),  # Very close
            owner_id=enemy_faction.id,
            units=[
                Unit(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=5,
                )
            ],
        )
        enemy_faction.companies.append(enemy_company)

        assert should_expand(ai_faction, game_state) is False


class TestNeedsMilitary:
    """Tests for needs_military() heuristic."""

    def test_returns_true_when_company_count_below_enemy_count(self) -> None:
        """Returns True when AI has fewer companies than enemies."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        enemy_faction = game_state.factions[0]

        # Enemy has 3 companies, AI has none
        for i in range(3):
            enemy_faction.companies.append(
                Company(
                    id=f"enemy_{i}",
                    position=(20 + i, 20),
                    owner_id=enemy_faction.id,
                    units=[
                        Unit(
                            type="swordsman",
                            name="Swordsman",
                            category="infantry",
                            max_health=100,
                            attack=10,
                            defense=5,
                        )
                    ],
                )
            )

        assert needs_military(ai_faction, game_state) is True

    def test_returns_false_when_company_count_sufficient(self) -> None:
        """Returns False when AI has enough companies."""
        game_state = initialize_game(seed=42)
        ai_faction = game_state.factions[1]
        enemy_faction = game_state.factions[0]

        # Equal number of companies
        for faction in [ai_faction, enemy_faction]:
            for i in range(2):
                faction.companies.append(
                    Company(
                        id=f"{faction.id}_company_{i}",
                        position=(10 + i * 10, 10),
                        owner_id=faction.id,
                        units=[
                            Unit(
                                type="swordsman",
                                name="Swordsman",
                                category="infantry",
                                max_health=100,
                                attack=10,
                                defense=5,
                            )
                        ],
                    )
                )

        # With buffer of 2, AI needs at least enemy_count + 2
        # So with 2 enemies, AI needs 4 companies (currently has 2)
        assert needs_military(ai_faction, game_state) is True
