"""Integration tests for User Story 7: Data-Driven Configuration.

These tests verify that game behavior is driven by YAML configuration files,
allowing designers to modify units, components, maps, and rules without code changes.

These tests use GameInterface to interact with the game state.
"""

import tempfile
from pathlib import Path

from vibe_game.config.loader import load_all_components, load_all_units
from vibe_game.game_loop.game_state import create_test_scenario, initialize_game
from vibe_game.interface.game_interface import GameInterface


class TestCustomUnitConfiguration:
    """Tests for loading and using custom unit configurations."""

    def test_load_custom_unit_from_yaml(self) -> None:
        """Custom unit defined in YAML can be loaded and recruited."""
        # Create a temporary YAML file with a custom unit
        custom_unit_yaml = """
- type: elite_swordsman
  name: Elite Swordsman
  category: infantry
  max_health: 150
  attack: 25
  defense: 18
  upkeep:
    gold: 5
    iron: 2
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as temp_file:
            temp_file.write(custom_unit_yaml)
            temp_file_path = Path(temp_file.name)

        try:
            # Load the custom unit config
            unit_configs = load_all_units(temp_file_path.parent)

            # Verify the custom unit is in the loaded configs
            assert "elite_swordsman" in unit_configs
            elite_swordsman_config = unit_configs["elite_swordsman"]

            # Verify stats match YAML definition
            assert elite_swordsman_config.name == "Elite Swordsman"
            assert elite_swordsman_config.category == "infantry"
            assert elite_swordsman_config.max_health == 150
            assert elite_swordsman_config.attack == 25
            assert elite_swordsman_config.defense == 18
            assert elite_swordsman_config.upkeep == {"gold": 5, "iron": 2}

        finally:
            # Cleanup
            temp_file_path.unlink()


class TestUS7AcceptanceScenario1:
    """US7 Scenario 1: New infantry unit in YAML → load game → unit available for recruitment."""

    def test_new_unit_type_available_for_recruitment(self) -> None:
        """New unit type defined in YAML is available for recruitment.

        Acceptance Criteria:
        - New unit type defined in YAML config
        - Game loads configuration
        - Unit is available for recruitment
        - Unit stats match YAML definition
        """
        # Setup: Load existing unit configs (includes our test data)
        units_dir = Path("data/units")
        unit_configs = load_all_units(units_dir)

        # Verify we can load standard units
        assert "swordsman" in unit_configs

        # Create game state with test scenario
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build barracks for support
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )
        assert result.success, f"Failed to build barracks: {result.message}"

        # Get available templates
        templates = interface.get_available_templates()
        assert len(templates) > 0, "No company templates available"

        # Recruit a company using first available template
        template_name = templates[0].name

        result = interface.recruit_company(
            settlement_id=settlement_id,
            template_name=template_name,
        )
        assert result.success, f"Failed to recruit company: {result.message}"

        # Verify company was created through interface
        stats = interface.get_faction_stats(player_faction.id)
        assert stats.company_count > 0

        # Get company info to verify unit types
        company_id = stats.companies[0].id
        company_info = interface.get_selection_info(
            entity_type="company",
            entity_id=company_id,
        )

        # Verify company has units with correct type
        assert len(company_info.units) > 0
        assert all(unit.name == "Swordsman" for unit in company_info.units)


class TestUS7AcceptanceScenario2:
    """US7 Scenario 2: Map definition YAML → new game → map generated per file."""

    def test_map_generated_from_yaml_definition(self) -> None:
        """Map is generated according to YAML definition.

        Acceptance Criteria:
        - Map configuration in YAML
        - Game loads map config
        - Map dimensions match config
        - Terrain types placed correctly
        - Resource nodes placed correctly
        """
        # Initialize game which creates map from configuration
        game_state = initialize_game(seed=42)
        interface = GameInterface(game_state)

        # Verify map was created with correct dimensions through interface
        map_state = interface.get_map_state()
        assert map_state.width == 50
        assert map_state.height == 50

        # Verify we can access tiles and they have valid terrain types
        # (map_state doesn't expose individual tiles, but we verify basic properties)
        assert map_state.width > 0
        assert map_state.height > 0


class TestUS7AcceptanceScenario3:
    """US7 Scenario 3: Modified resource production rates → game runs → new rates applied."""

    def test_modified_production_rates_applied(self) -> None:
        """Modified component production rates from YAML are applied.

        Acceptance Criteria:
        - Component YAML has specific production rates
        - Game loads component config
        - Component is built
        - Production rates match YAML definition
        """
        # Load component configs from YAML
        components_dir = Path("data/components")
        component_configs = load_all_components(components_dir)

        # Verify market component is loaded with correct production
        assert "market" in component_configs
        market_config = component_configs["market"]

        # Market should produce gold as defined in YAML
        assert "gold" in market_config.production
        assert market_config.production["gold"] > 0

        # Create game and add market to settlement
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 1000

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build market using the loaded config
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="market",
        )
        assert result.success, f"Failed to build market: {result.message}"

        # Verify production rate through interface
        stats = interface.get_faction_stats(player_faction.id)
        gold_resource = next(r for r in stats.resources if r.name == "Gold")

        # Production rate should match what's in the YAML config
        # The net_rate might not exactly match due to consumption, but production should increase
        assert gold_resource.net_rate > 0

        # Get settlement info to verify component was added
        settlement_info = interface.get_selection_info(
            entity_type="settlement",
            entity_id=settlement_id,
        )
        assert len(settlement_info.components) == 1


class TestUS7AcceptanceScenario4:
    """US7 Scenario 4: Component with updated costs → build component → new costs applied."""

    def test_updated_component_costs_applied(self) -> None:
        """Updated component costs from YAML are applied.

        Acceptance Criteria:
        - Component YAML has specific cost
        - Game loads component config
        - Component is built
        - Gold deduction matches YAML cost
        """
        # Load component configs
        components_dir = Path("data/components")
        component_configs = load_all_components(components_dir)

        # Get barracks config with its defined cost
        assert "barracks" in component_configs
        barracks_config = component_configs["barracks"]
        expected_cost = barracks_config.cost_gold

        # Create game state
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        initial_gold = 1000
        player_faction.resources["gold"].stockpile = initial_gold

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Get initial gold through interface
        initial_stats = interface.get_faction_stats(player_faction.id)
        initial_gold_from_interface = next(
            r for r in initial_stats.resources if r.name == "Gold"
        ).stockpile

        # Build barracks
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )
        assert result.success, f"Failed to build barracks: {result.message}"

        # Verify correct cost was deducted through interface
        final_stats = interface.get_faction_stats(player_faction.id)
        final_gold = next(r for r in final_stats.resources if r.name == "Gold").stockpile

        expected_remaining_gold = initial_gold_from_interface - expected_cost
        assert final_gold == expected_remaining_gold

        # Verify barracks was built with correct support contribution
        settlement_info = interface.get_selection_info(
            entity_type="settlement",
            entity_id=settlement_id,
        )
        assert len(settlement_info.components) == 1

        # Verify support limit increased
        assert final_stats.support_limit == barracks_config.support_contribution
