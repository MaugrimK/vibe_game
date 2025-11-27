"""Unit tests for economy module: Resource, Faction, and production functions."""

import pytest

from vibe_game.economy.resources import Faction, Resource


class TestResource:
    """Tests for Resource entity (T026)."""

    def test_resource_creation_with_valid_data(self):
        """Test creating a resource with all required fields."""
        resource = Resource(type="gold", stockpile=1000, production_rate=10, consumption_rate=5)
        assert resource.type == "gold"
        assert resource.stockpile == 1000
        assert resource.production_rate == 10
        assert resource.consumption_rate == 5

    def test_resource_with_zero_values(self):
        """Test resource with zero production and consumption rates."""
        resource = Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0)
        assert resource.stockpile == 0
        assert resource.production_rate == 0
        assert resource.consumption_rate == 0

    def test_resource_validation_negative_stockpile(self):
        """Test that negative stockpile is allowed (deficit spending for gold)."""
        resource = Resource(type="gold", stockpile=-50, production_rate=10, consumption_rate=15)
        # Gold can go negative temporarily
        assert resource.stockpile == -50

    def test_resource_validation_negative_production_rate(self):
        """Test that negative production rate raises error."""
        with pytest.raises(ValueError, match="production_rate must be >= 0"):
            Resource(type="wood", stockpile=0, production_rate=-5, consumption_rate=0)

    def test_resource_validation_negative_consumption_rate(self):
        """Test that negative consumption rate raises error."""
        with pytest.raises(ValueError, match="consumption_rate must be >= 0"):
            Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=-3)


class TestFaction:
    """Tests for Faction entity (T028)."""

    def test_faction_creation_with_resources(self):
        """Test creating a faction with all five resource types."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # Verify all 5 resource types exist
        assert "gold" in faction.resources
        assert "wood" in faction.resources
        assert "stone" in faction.resources
        assert "iron" in faction.resources
        assert "mana" in faction.resources

        # Verify default values
        assert faction.resources["gold"].stockpile == 1000
        assert faction.resources["wood"].production_rate == 0
        assert faction.resources["wood"].consumption_rate == 0

    def test_faction_support_limit_calculation(self):
        """Test that support_limit is calculated from settlements."""
        # This test will be expanded once Settlement is implemented
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # With no settlements, support limit should be 0
        assert faction.support_limit == 0

    def test_faction_resource_tracking(self):
        """Test updating faction resources."""
        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # Update gold stockpile
        faction.resources["gold"].stockpile += 100
        assert faction.resources["gold"].stockpile == 1100

        # Update production rate
        faction.resources["wood"].production_rate = 5
        assert faction.resources["wood"].production_rate == 5

    def test_faction_ai_flag(self):
        """Test AI faction creation."""
        ai_faction = Faction(id="ai1", name="AI Opponent", is_ai=True)
        assert ai_faction.is_ai is True


class TestResourceShortfall:
    """Tests for calculate_resource_shortfall() function (T036)."""

    def test_shortfall_calculation_when_consumption_exceeds_production(self):
        """Test shortfall calculation when consumption > production."""
        from vibe_game.economy.production import calculate_resource_shortfall

        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # Set up resource shortfall
        faction.resources["wood"].production_rate = 3
        faction.resources["wood"].consumption_rate = 8
        faction.resources["stone"].production_rate = 5
        faction.resources["stone"].consumption_rate = 6

        shortfall = calculate_resource_shortfall(faction)

        assert shortfall["wood"] == 5  # 8 - 3
        assert shortfall["stone"] == 1  # 6 - 5
        assert "gold" not in shortfall  # No shortfall for gold
        assert "iron" not in shortfall
        assert "mana" not in shortfall

    def test_no_shortfall_when_production_meets_consumption(self):
        """Test that no shortfall is calculated when production >= consumption."""
        from vibe_game.economy.production import calculate_resource_shortfall

        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # All resources balanced
        for resource_type in ["wood", "stone", "iron", "mana"]:
            faction.resources[resource_type].production_rate = 10
            faction.resources[resource_type].consumption_rate = 5

        shortfall = calculate_resource_shortfall(faction)

        assert len(shortfall) == 0


class TestEconomyUpdate:
    """Tests for update_economy() function (T034)."""

    def test_gold_accumulation_when_production_exceeds_consumption(self):
        """Test gold increases when production > consumption."""
        from vibe_game.economy.production import update_economy

        faction = Faction(id="player1", name="Test Player", is_ai=False)
        faction.resources["gold"].production_rate = 20
        faction.resources["gold"].consumption_rate = 0
        initial_gold = faction.resources["gold"].stockpile

        update_economy(faction)

        assert faction.resources["gold"].stockpile == initial_gold + 20

    def test_resource_shortfall_penalty(self):
        """Test that resource shortfall reduces gold income (FR-004)."""
        from vibe_game.economy.production import update_economy

        faction = Faction(id="player1", name="Test Player", is_ai=False)
        faction.resources["gold"].production_rate = 100
        faction.resources["wood"].production_rate = 2
        faction.resources["wood"].consumption_rate = 10  # 8 shortfall

        initial_gold = faction.resources["gold"].stockpile
        update_economy(faction)

        # Gold income should be reduced due to shortfall
        # Penalty = shortfall * 1 gold per unit (per game rules)
        expected_penalty = 8 * 1  # 8 gold
        expected_gold = initial_gold + 100 - expected_penalty
        assert faction.resources["gold"].stockpile == expected_gold

    def test_production_from_settlement_components(self):
        """Test that production rates come from settlement components (FR-005)."""
        # This test will be expanded once Settlement and Component are implemented
        from vibe_game.economy.production import update_economy

        faction = Faction(id="player1", name="Test Player", is_ai=False)
        # For now, just verify the function handles current state
        update_economy(faction)
        assert faction.resources["gold"].stockpile >= 0
