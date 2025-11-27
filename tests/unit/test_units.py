"""Unit tests for Unit and Company entities (US2).

This module tests the core military unit mechanics:
- Unit creation from UnitConfig
- Health tracking
- Company composition
- Movement mechanics
"""

import pytest
from pydantic import ValidationError

from vibe_game.config.loader import UnitConfig
from vibe_game.economy.resources import Faction
from vibe_game.exceptions import (
    InsufficientResourcesError,
    InvalidPositionError,
    SupportLimitExceededError,
)
from vibe_game.map.map import Map
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company, move_company, recruit_company
from vibe_game.units.unit import Unit


class TestUnit:
    """Test the Unit entity."""

    def test_unit_creation_from_config(self):
        """Test creating a Unit from UnitConfig."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=10,
            defense=8,
            upkeep={"wood": 1, "iron": 1},
        )

        unit = Unit.from_config(config)

        assert unit.type == "swordsman"
        assert unit.name == "Swordsman"
        assert unit.category == "infantry"
        assert unit.max_health == 100
        assert unit.health == 100  # Current health should start at max
        assert unit.attack == 10
        assert unit.defense == 8
        assert unit.upkeep == {"wood": 1, "iron": 1}
        assert unit.experience == 0  # Experience starts at 0

    def test_unit_health_tracking(self):
        """Test that unit health can be tracked and modified."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=150,
            attack=15,
            defense=12,
            upkeep={"wood": 2, "iron": 2},
        )

        unit = Unit.from_config(config)

        # Verify initial health
        assert unit.health == 150
        assert unit.max_health == 150

        # Take damage
        unit.health = 100
        assert unit.health == 100

        # Health cannot exceed max
        unit.health = 200
        assert unit.health == 150  # Should be clamped to max_health

        # Health can go to 0
        unit.health = 0
        assert unit.health == 0

        # Health cannot be negative
        unit.health = -10
        assert unit.health == 0  # Should be clamped to 0

    def test_unit_attack_defense_stats(self):
        """Test that attack and defense stats are properly initialized."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=80,
            attack=12,
            defense=5,
            upkeep={"wood": 1},
        )

        unit = Unit.from_config(config)

        assert unit.attack == 12
        assert unit.defense == 5

    def test_unit_upkeep_tracking(self):
        """Test that unit upkeep costs are tracked correctly."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="support",
            max_health=60,
            attack=2,
            defense=3,
            upkeep={"wood": 1, "mana": 2},
        )

        unit = Unit.from_config(config)

        assert unit.upkeep == {"wood": 1, "mana": 2}

    def test_unit_experience_tracking(self):
        """Test that unit experience can be tracked."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=10,
            defense=8,
        )

        unit = Unit.from_config(config)

        # Experience starts at 0
        assert unit.experience == 0

        # Experience can be increased
        unit.experience = 50
        assert unit.experience == 50

        # Experience cannot be negative
        unit.experience = -10
        assert unit.experience == 0

    def test_unit_validation_max_health_positive(self):
        """Test that max_health must be greater than 0."""
        with pytest.raises(ValidationError):
            UnitConfig(
                type="invalid",
                name="Invalid",
                category="infantry",
                max_health=0,  # Invalid: must be > 0
                attack=10,
                defense=8,
            )

    def test_unit_validation_attack_defense_non_negative(self):
        """Test that attack and defense must be >= 0."""
        # Attack can be 0 (valid)
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="support",
            max_health=60,
            attack=0,
            defense=5,
        )
        unit = Unit.from_config(config)
        assert unit.attack == 0

        # Defense can be 0 (valid)
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=80,
            attack=12,
            defense=0,
        )
        unit = Unit.from_config(config)
        assert unit.defense == 0

        # Negative attack should fail
        with pytest.raises(ValidationError):
            UnitConfig(
                type="invalid",
                name="Invalid",
                category="infantry",
                max_health=100,
                attack=-5,  # Invalid
                defense=8,
            )

        # Negative defense should fail
        with pytest.raises(ValidationError):
            UnitConfig(
                type="invalid",
                name="Invalid",
                category="infantry",
                max_health=100,
                attack=10,
                defense=-3,  # Invalid
            )


class TestCompany:
    """Test the Company entity."""

    def test_company_creation(self):
        """Test creating a Company with units."""
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=120,
                    attack=15,
                    defense=10,
                )
            )
            for _ in range(4)
        ]

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=units,
        )

        assert company.id == "company_1"
        assert company.position == (10, 10)
        assert company.owner_id == "player1"
        assert len(company.units) == 4
        assert company.experience == 0  # Default experience

    def test_company_position_tracking(self):
        """Test that company position can be tracked and updated."""
        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(5, 5),
            owner_id="player1",
            units=[unit],
        )

        assert company.position == (5, 5)

        company.position = (10, 15)
        assert company.position == (10, 15)

    def test_company_experience(self):
        """Test that company experience is tracked."""
        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # Default experience should be 0
        assert company.experience == 0

        # Experience can be increased
        company.experience = 100
        assert company.experience == 100

    def test_company_zone_of_control_radius(self):
        """Test that zone_of_control_radius is calculated correctly."""
        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # ZoC radius should be calculated correctly
        assert company.zone_of_control_radius > 0
        assert company.zone_of_control_radius == 3  # Default base radius

    def test_company_validation_at_least_one_unit_required(self):
        """Test that a company must have at least 1 unit."""
        with pytest.raises(ValueError, match="must have at least 1 unit"):
            Company(
                id="company_1",
                position=(10, 10),
                owner_id="player1",
                units=[],  # Invalid: at least 1 unit required
            )

    def test_company_validation_max_units(self):
        """Test that units cannot exceed 6 slots."""
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=8,
                )
            )
            for _ in range(7)  # Too many!
        ]

        with pytest.raises(ValueError, match="cannot exceed 6 units"):
            Company(
                id="company_1",
                position=(10, 10),
                owner_id="player1",
                units=units,
            )


class TestRecruitCompany:
    """Test the recruit_company() function."""

    def _create_test_settlement_with_barracks(
        self, faction: Faction, support_limit: int = 3
    ) -> Settlement:
        """Helper to create a settlement with barracks for testing."""
        from vibe_game.config.loader import ComponentConfig
        from vibe_game.settlements.components import Component

        settlement = Settlement(
            id="settlement_1",
            name="Test City",
            position=(10, 10),
            owner=faction,
            upgrade_level=1,
        )
        faction.settlements.append(settlement)

        # Add barracks for support capacity
        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=support_limit,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        return settlement

    def test_recruit_company_creates_company_at_settlement(self):
        """Test that recruit_company creates a company at the settlement position."""
        # Create faction with sufficient gold
        faction = Faction(id="player1", name="Player", is_ai=False)
        faction.resources["gold"].stockpile = 500

        # Create settlement
        game_map = Map(width=50, height=50)
        settlement = Settlement(
            id="settlement_1",
            name="Test City",
            position=(10, 10),
            owner=faction,
            upgrade_level=1,
        )
        faction.settlements.append(settlement)

        # Place settlement on map
        tile = game_map.get_tile(10, 10)
        if tile:
            tile.occupant = settlement

        # Add barracks to settlement for support capacity
        from vibe_game.config.loader import ComponentConfig
        from vibe_game.settlements.components import Component

        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=3,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        # Define unit configs
        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            ),
        }

        # Define composition
        composition = {
            "units": ["swordsman", "swordsman", "swordsman", "swordsman"],
        }

        # Recruit company
        company = recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
        )

        # Verify company created
        assert company is not None
        # Company should be spawned near settlement, not at exact position
        settlement_x, settlement_y = settlement.position
        company_x, company_y = company.position
        distance = max(abs(company_x - settlement_x), abs(company_y - settlement_y))
        assert distance <= 5, f"Company spawned too far from settlement (distance: {distance})"
        assert company.position != settlement.position, "Company should not spawn on settlement"
        assert company.owner_id == "player1"
        assert len(company.units) == 4
        assert company.units[0].type == "swordsman"
        assert company.units[1].type == "swordsman"
        assert company.units[2].type == "swordsman"
        assert company.units[3].type == "swordsman"

    def test_recruit_company_deducts_gold(self):
        """Test that recruiting a company deducts gold from faction."""
        faction = Faction(id="player1", name="Player", is_ai=False)
        initial_gold = 500
        faction.resources["gold"].stockpile = initial_gold

        game_map = Map(width=50, height=50)
        settlement = self._create_test_settlement_with_barracks(faction)

        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            ),
        }

        composition = {"units": ["swordsman"]}

        # Define recruitment cost (calculated from unit composition)
        recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
            recruitment_cost=100,
        )

        # Gold should be deducted
        assert faction.resources["gold"].stockpile == initial_gold - 100

    def test_recruit_company_adds_to_faction(self):
        """Test that recruited company is added to faction.companies."""
        faction = Faction(id="player1", name="Player", is_ai=False)
        faction.resources["gold"].stockpile = 500

        game_map = Map(width=50, height=50)
        settlement = self._create_test_settlement_with_barracks(faction)

        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            ),
        }

        composition = {"units": ["swordsman"]}

        initial_company_count = len(faction.companies)

        company = recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
        )

        # Company should be added to faction
        assert len(faction.companies) == initial_company_count + 1
        assert company in faction.companies

    def test_recruit_company_updates_consumption_rates(self):
        """Test that recruiting updates faction resource consumption rates."""
        faction = Faction(id="player1", name="Player", is_ai=False)
        faction.resources["gold"].stockpile = 500

        game_map = Map(width=50, height=50)
        settlement = self._create_test_settlement_with_barracks(faction)

        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
                upkeep={"wood": 2, "iron": 1},
            ),
        }

        composition = {
            "units": ["swordsman", "swordsman", "swordsman"],
        }

        # Check initial consumption rates
        assert faction.resources["wood"].consumption_rate == 0
        assert faction.resources["iron"].consumption_rate == 0

        recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
        )

        # Consumption rates should be updated
        # 3x Swordsman: wood=6, iron=3
        # Total: wood=6, iron=3
        assert faction.resources["wood"].consumption_rate == 6
        assert faction.resources["iron"].consumption_rate == 3

    def test_recruit_company_enforces_support_limit(self):
        """Test that recruitment fails if support limit is reached."""
        faction = Faction(id="player1", name="Player", is_ai=False)
        faction.resources["gold"].stockpile = 5000

        game_map = Map(width=50, height=50)
        settlement = Settlement(
            id="settlement_1",
            name="Test City",
            position=(10, 10),
            owner=faction,
            upgrade_level=1,
        )
        faction.settlements.append(settlement)

        # Add component with support_contribution = 2 (can support 2 companies)
        from vibe_game.config.loader import ComponentConfig
        from vibe_game.settlements.components import Component

        barracks_config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=100,
            production={},
            support_contribution=2,
        )
        barracks = Component.from_config(barracks_config)
        settlement.components.append(barracks)

        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            ),
        }

        composition = {"units": ["swordsman"]}

        # Recruit 2 companies (should succeed)
        recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
        )
        recruit_company(
            faction=faction,
            settlement=settlement,
            composition=composition,
            unit_configs=unit_configs,
            game_map=game_map,
        )

        # Support limit reached (2/2)
        assert len(faction.companies) == 2
        assert faction.support_limit == 2

        # Try to recruit 3rd company (should fail)
        with pytest.raises(SupportLimitExceededError, match="Support limit"):
            recruit_company(
                faction=faction,
                settlement=settlement,
                composition=composition,
                unit_configs=unit_configs,
                game_map=game_map,
            )

    def test_recruit_company_insufficient_resources(self):
        """Test that recruitment fails with insufficient gold."""
        faction = Faction(id="player1", name="Player", is_ai=False)
        faction.resources["gold"].stockpile = 50  # Not enough

        game_map = Map(width=50, height=50)
        settlement = self._create_test_settlement_with_barracks(faction)

        unit_configs = {
            "swordsman": UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            ),
        }

        composition = {"units": ["swordsman"]}

        # Should raise InsufficientResourcesError
        with pytest.raises(InsufficientResourcesError):
            recruit_company(
                faction=faction,
                settlement=settlement,
                composition=composition,
                unit_configs=unit_configs,
                game_map=game_map,
                recruitment_cost=100,
            )


class TestMoveCompany:
    """Test the move_company() function."""

    def test_move_company_to_valid_position(self):
        """Test moving a company to a valid empty tile."""
        game_map = Map(width=50, height=50)

        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # Mark initial position as occupied
        game_map.get_tile(10, 10).occupant = company

        # Move to new position
        move_company(company, (15, 20), game_map)

        # Verify position updated
        assert company.position == (15, 20)

        # Verify tile occupancy updated
        assert game_map.get_tile(10, 10).occupant is None
        assert game_map.get_tile(15, 20).occupant == company

    def test_move_company_updates_tile_occupancy(self):
        """Test that moving updates tile occupancy correctly."""
        game_map = Map(width=50, height=50)

        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(5, 5),
            owner_id="player1",
            units=[unit],
        )

        # Initial tile occupancy
        game_map.get_tile(5, 5).occupant = company

        # Move company
        move_company(company, (10, 10), game_map)

        # Old position should be empty
        assert game_map.get_tile(5, 5).occupant is None

        # New position should have company
        assert game_map.get_tile(10, 10).occupant == company

    def test_move_company_invalid_position_out_of_bounds(self):
        """Test that moving to out-of-bounds position raises error."""
        game_map = Map(width=50, height=50)

        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # Try to move out of bounds
        with pytest.raises(InvalidPositionError, match="out of bounds"):
            move_company(company, (100, 100), game_map)

        with pytest.raises(InvalidPositionError, match="out of bounds"):
            move_company(company, (-1, 5), game_map)

    def test_move_company_invalid_position_not_passable(self):
        """Test that moving to non-passable tile raises error."""
        game_map = Map(width=50, height=50)

        # Make a tile non-passable (water)
        water_tile = game_map.get_tile(15, 15)
        water_tile.terrain_type = "water"
        water_tile.passable = False

        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # Try to move to water
        with pytest.raises(InvalidPositionError, match="not passable"):
            move_company(company, (15, 15), game_map)

    def test_move_company_invalid_position_occupied(self):
        """Test that moving to occupied tile raises error."""
        game_map = Map(width=50, height=50)

        unit1 = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        unit2 = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company1 = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit1],
        )

        company2 = Company(
            id="company_2",
            position=(15, 15),
            owner_id="player1",
            units=[unit2],
        )

        # Mark positions as occupied
        game_map.get_tile(10, 10).occupant = company1
        game_map.get_tile(15, 15).occupant = company2

        # Try to move company1 to company2's position
        with pytest.raises(InvalidPositionError, match="occupied"):
            move_company(company1, (15, 15), game_map)

    def test_move_company_position_unchanged_on_error(self):
        """Test that company position doesn't change if move fails."""
        game_map = Map(width=50, height=50)

        unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=120,
                attack=15,
                defense=10,
            )
        )

        company = Company(
            id="company_1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        original_position = company.position

        # Try invalid move
        try:
            move_company(company, (100, 100), game_map)
        except InvalidPositionError:
            pass

        # Position should be unchanged
        assert company.position == original_position
