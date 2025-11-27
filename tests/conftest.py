"""Pytest fixtures for Vibe Game tests."""

import pytest


@pytest.fixture
def create_test_game_with_company():
    """Create a test game with a company and optionally a friendly settlement.

    Returns a factory function that takes a friendly_settlement parameter.
    If True, creates a settlement near the company (within ZoS).
    If False, creates the company far from any settlement.
    """

    def _create_game(friendly_settlement: bool = True):
        from vibe_game.economy.resources import Faction
        from vibe_game.game_loop.game_state import GameState
        from vibe_game.map.map import Map
        from vibe_game.settlements.settlement import Settlement
        from vibe_game.units.company import Company
        from vibe_game.units.unit import Unit

        # Create game state
        game = GameState()

        # Create faction
        faction = Faction(id="player", name="Player", is_ai=False)
        game.factions.append(faction)

        # Create map
        game.map = Map(width=100, height=100)

        # Create settlement if requested
        if friendly_settlement:
            settlement = Settlement(
                id="settlement_1",
                name="Capital",
                position=(10, 10),
                owner=faction,
                upgrade_level=1,
            )
            faction.settlements.append(settlement)
            game.map.get_tile(10, 10).occupant = settlement

            # Company positioned near settlement (within ZoS)
            company_position = (12, 12)
        else:
            # Company positioned far from any settlement
            company_position = (50, 50)

        # Create a company with units
        unit = Unit(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=15,
            defense=10,
        )

        company = Company(
            id="company_1",
            position=company_position,
            owner_id=faction.id,
            units=[unit],
        )
        company.set_owner(faction)  # Set the owner reference for tests

        faction.companies.append(company)
        game.map.get_tile(*company_position).occupant = company

        return game

    return _create_game
