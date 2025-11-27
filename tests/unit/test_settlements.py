"""Unit tests for settlements module: Settlement, Component, and management functions."""

import pytest

from vibe_game.economy.resources import Faction
from vibe_game.exceptions import InsufficientResourcesError, InvalidPositionError
from vibe_game.map.map import Map
from vibe_game.settlements.components import Component, add_component
from vibe_game.settlements.settlement import Settlement, build_settlement, upgrade_settlement


class TestSettlement:
    """Tests for Settlement entity (T030)."""

    def test_settlement_creation_with_position(self):
        """Test creating a settlement with valid attributes."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="settlement_1", name="Test Town", position=(10, 10), owner=faction, upgrade_level=1
        )
        assert settlement.id == "settlement_1"
        assert settlement.name == "Test Town"
        assert settlement.position == (10, 10)
        assert settlement.owner == faction
        assert settlement.upgrade_level == 1
        assert len(settlement.components) == 0

    def test_settlement_component_slots_by_level(self):
        """Test component slots increase with upgrade level."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement_lvl1 = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )
        settlement_lvl3 = Settlement(
            id="s2", name="City", position=(10, 10), owner=faction, upgrade_level=3
        )
        settlement_lvl5 = Settlement(
            id="s3", name="Metropolis", position=(15, 15), owner=faction, upgrade_level=5
        )

        # Component slots should increase with level
        assert settlement_lvl1.component_slots == 2
        assert settlement_lvl3.component_slots == 4
        assert settlement_lvl5.component_slots == 6

    def test_settlement_components_list_management(self):
        """Test adding and tracking components in settlement."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )

        # Create mock component
        component = Component(
            type="market",
            name="Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
            build_time=0,
        )

        settlement.components.append(component)
        assert len(settlement.components) == 1
        assert settlement.components[0].type == "market"

    def test_settlement_zone_radii_by_level(self):
        """Test ZoS and ZoP radii based on upgrade level."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement_lvl1 = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )
        settlement_lvl5 = Settlement(
            id="s2", name="Metropolis", position=(10, 10), owner=faction, upgrade_level=5
        )

        # Zone radii should increase with level
        assert settlement_lvl1.zone_of_supply_radius == 3
        assert settlement_lvl1.zone_of_population_radius == 5

        assert settlement_lvl5.zone_of_supply_radius == 7
        assert settlement_lvl5.zone_of_population_radius == 13

    def test_settlement_upgrade_level_validation(self):
        """Test upgrade level must be between 1 and 5."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)

        with pytest.raises(ValueError, match="upgrade_level must be between 1 and 5"):
            Settlement(id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=0)

        with pytest.raises(ValueError, match="upgrade_level must be between 1 and 5"):
            Settlement(id="s2", name="Town", position=(5, 5), owner=faction, upgrade_level=6)


class TestComponent:
    """Tests for Component entity (T032)."""

    def test_component_creation_from_config(self):
        """Test creating a component with all attributes."""
        component = Component(
            type="market",
            name="Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
            build_time=0,
        )
        assert component.type == "market"
        assert component.name == "Market"
        assert component.cost_gold == 100
        assert component.production["gold"] == 10
        assert component.support_contribution == 0

    def test_component_production(self):
        """Test component production values."""
        market = Component(
            type="market",
            name="Market",
            cost_gold=100,
            production={"gold": 10, "wood": 2},
            support_contribution=0,
            build_time=0,
        )
        assert market.production["gold"] == 10
        assert market.production["wood"] == 2

    def test_component_support_contribution(self):
        """Test component support contribution."""
        barracks = Component(
            type="barracks",
            name="Barracks",
            cost_gold=200,
            production={},
            support_contribution=2,
            build_time=0,
        )
        assert barracks.support_contribution == 2


class TestBuildSettlement:
    """Tests for build_settlement() function (T038)."""

    def test_settlement_creation_at_valid_position(self):
        """Test settlement is created at valid position."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        game_map = Map(width=50, height=50)

        settlement = build_settlement(
            faction=faction, position=(25, 25), name="New Town", game_map=game_map
        )

        assert settlement.position == (25, 25)
        assert settlement.owner == faction
        assert settlement in faction.settlements

    def test_gold_deduction_on_build(self):
        """Test gold is deducted when building settlement."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        game_map = Map(width=50, height=50)
        initial_gold = faction.resources["gold"].stockpile

        build_settlement(
            faction=faction, position=(25, 25), name="New Town", game_map=game_map, cost=500
        )

        assert faction.resources["gold"].stockpile == initial_gold - 500

    def test_build_settlement_invalid_position(self):
        """Test InvalidPositionError for invalid position (out of bounds)."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        game_map = Map(width=50, height=50)

        with pytest.raises(InvalidPositionError, match="Position .* is out of map bounds"):
            build_settlement(
                faction=faction, position=(100, 100), name="Invalid Town", game_map=game_map
            )

    def test_build_settlement_insufficient_resources(self):
        """Test InsufficientResourcesError when not enough gold."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        faction.resources["gold"].stockpile = 100  # Not enough
        game_map = Map(width=50, height=50)

        with pytest.raises(InsufficientResourcesError, match="Insufficient gold"):
            build_settlement(
                faction=faction,
                position=(25, 25),
                name="Expensive Town",
                game_map=game_map,
                cost=500,
            )


class TestUpgradeSettlement:
    """Tests for upgrade_settlement() function (T040)."""

    def test_upgrade_increments_level(self):
        """Test upgrade increments settlement level."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )

        upgrade_settlement(settlement, faction, cost=200)

        assert settlement.upgrade_level == 2

    def test_component_slots_increase_on_upgrade(self):
        """Test component slots increase after upgrade."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )
        initial_slots = settlement.component_slots

        upgrade_settlement(settlement, faction, cost=200)

        assert settlement.component_slots > initial_slots

    def test_zone_radii_expansion_on_upgrade(self):
        """Test zone radii expand after upgrade."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )
        initial_zos = settlement.zone_of_supply_radius
        initial_zop = settlement.zone_of_population_radius

        upgrade_settlement(settlement, faction, cost=200)

        assert settlement.zone_of_supply_radius > initial_zos
        assert settlement.zone_of_population_radius > initial_zop

    def test_gold_deduction_on_upgrade(self):
        """Test gold is deducted on upgrade."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )
        initial_gold = faction.resources["gold"].stockpile

        upgrade_settlement(settlement, faction, cost=300)

        assert faction.resources["gold"].stockpile == initial_gold - 300

    def test_upgrade_max_level_error(self):
        """Test ValueError when trying to upgrade beyond max level."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Metropolis", position=(5, 5), owner=faction, upgrade_level=5
        )

        with pytest.raises(ValueError, match="Settlement is already at max level"):
            upgrade_settlement(settlement, faction, cost=300)

    def test_upgrade_insufficient_resources_error(self):
        """Test InsufficientResourcesError when not enough gold."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        faction.resources["gold"].stockpile = 50  # Not enough
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )

        with pytest.raises(InsufficientResourcesError, match="Insufficient gold"):
            upgrade_settlement(settlement, faction, cost=300)


class TestAddComponent:
    """Tests for add_component() function (T042)."""

    def test_component_added_to_settlement(self):
        """Test component is added to settlement."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )

        component = add_component(
            settlement=settlement,
            faction=faction,
            component_type="market",
            component_name="Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
        )

        assert component in settlement.components
        assert len(settlement.components) == 1

    def test_gold_deduction_on_add_component(self):
        """Test gold is deducted when adding component."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )
        initial_gold = faction.resources["gold"].stockpile

        add_component(
            settlement=settlement,
            faction=faction,
            component_type="market",
            component_name="Market",
            cost_gold=150,
            production={"gold": 10},
            support_contribution=0,
        )

        assert faction.resources["gold"].stockpile == initial_gold - 150

    def test_add_component_no_available_slots_error(self):
        """Test ValueError when no available slots."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=1
        )

        # Fill all slots (level 1 has 2 slots)
        for i in range(settlement.component_slots):
            add_component(
                settlement=settlement,
                faction=faction,
                component_type=f"comp_{i}",
                component_name=f"Component {i}",
                cost_gold=10,
                production={},
                support_contribution=0,
            )

        # Try to add one more
        with pytest.raises(ValueError, match="No available component slots"):
            add_component(
                settlement=settlement,
                faction=faction,
                component_type="extra",
                component_name="Extra",
                cost_gold=10,
                production={},
                support_contribution=0,
            )

    def test_add_component_insufficient_resources_error(self):
        """Test InsufficientResourcesError when not enough gold."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        faction.resources["gold"].stockpile = 50  # Not enough
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )

        with pytest.raises(InsufficientResourcesError, match="Insufficient gold"):
            add_component(
                settlement=settlement,
                faction=faction,
                component_type="expensive",
                component_name="Expensive Component",
                cost_gold=200,
                production={},
                support_contribution=0,
            )

    def test_add_component_duplicate_type_error(self):
        """Test ValueError when attempting to build duplicate component type."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )

        # Add a market component
        add_component(
            settlement=settlement,
            faction=faction,
            component_type="market",
            component_name="Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
        )

        # Try to add another market - should fail
        with pytest.raises(ValueError, match="already exists"):
            add_component(
                settlement=settlement,
                faction=faction,
                component_type="market",
                component_name="Market",
                cost_gold=100,
                production={"gold": 10},
                support_contribution=0,
            )

    def test_add_support_component_updates_faction_support_limit(self):
        """Test that adding a support component updates faction support_limit."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        settlement = Settlement(
            id="s1", name="Town", position=(5, 5), owner=faction, upgrade_level=2
        )
        faction.settlements.append(settlement)

        initial_support = faction.support_limit

        add_component(
            settlement=settlement,
            faction=faction,
            component_type="barracks",
            component_name="Barracks",
            cost_gold=200,
            production={},
            support_contribution=2,
        )

        # Support limit should have increased
        assert faction.support_limit == initial_support + 2
