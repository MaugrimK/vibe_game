"""Contract tests for configuration schemas.

This module tests the Pydantic models used for validating YAML configuration files.
Tests cover valid configurations, validation rules, and error handling.
"""

import tempfile
from pathlib import Path

import pytest
from pydantic import ValidationError

from vibe_game.config.loader import (
    ComponentConfig,
    ConfigurationError,
    GameRulesConfig,
    MapConfig,
    UnitConfig,
    load_all_components,
    load_all_units,
    load_config,
)


class TestUnitConfig:
    """Tests for UnitConfig Pydantic model."""

    def test_valid_unit_config(self) -> None:
        """Test creating a valid unit configuration with all required fields."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=10,
            defense=8,
            upkeep={"wood": 1, "iron": 1},
        )

        assert config.type == "swordsman"
        assert config.name == "Swordsman"
        assert config.category == "infantry"
        assert config.max_health == 100
        assert config.attack == 10
        assert config.defense == 8
        assert config.upkeep == {"wood": 1, "iron": 1}

    def test_unit_config_with_defaults(self) -> None:
        """Test unit config with default upkeep (empty dict)."""
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=80,
            attack=15,
            defense=5,
        )

        assert config.upkeep == {}

    def test_unit_config_invalid_negative_health(self) -> None:
        """Test that negative max_health is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UnitConfig(
                type="invalid",
                name="Invalid Unit",
                category="infantry",
                max_health=-10,
                attack=10,
                defense=5,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("max_health",) for error in errors)

    def test_unit_config_invalid_zero_health(self) -> None:
        """Test that zero max_health is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UnitConfig(
                type="invalid",
                name="Invalid Unit",
                category="infantry",
                max_health=0,
                attack=10,
                defense=5,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("max_health",) for error in errors)

    def test_unit_config_invalid_negative_attack(self) -> None:
        """Test that negative attack is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UnitConfig(
                type="invalid",
                name="Invalid Unit",
                category="infantry",
                max_health=100,
                attack=-5,
                defense=5,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("attack",) for error in errors)

    def test_unit_config_invalid_negative_defense(self) -> None:
        """Test that negative defense is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UnitConfig(
                type="invalid",
                name="Invalid Unit",
                category="infantry",
                max_health=100,
                attack=10,
                defense=-5,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("defense",) for error in errors)

    def test_unit_config_valid_category(self) -> None:
        """Test that valid categories are accepted.

        Note: Currently only 'infantry' has actual data file implementations.
        Other categories (cavalry, archer, specialty, support) are reserved for future use.
        """
        # Test the only currently implemented category
        config = UnitConfig(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=10,
            defense=5,
        )
        assert config.category == "infantry"

    def test_unit_config_invalid_category(self) -> None:
        """Test that invalid category is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            UnitConfig(
                type="invalid",
                name="Invalid Unit",
                category="invalid_category",
                max_health=100,
                attack=10,
                defense=5,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("category",) for error in errors)

    def test_load_actual_unit_data_files(self) -> None:
        """Test loading actual unit data files from data/units directory.

        This ensures that actual YAML configuration files are valid and can be loaded.
        """
        units_dir = Path("data/units")
        assert units_dir.exists(), f"Units directory not found: {units_dir}"

        # Load all units from actual data files
        unit_configs = load_all_units(units_dir)

        # Verify at least one unit type exists
        assert len(unit_configs) > 0, "No unit configs found in data/units"

        # Verify infantry/swordsman exists (the only implemented type)
        assert "swordsman" in unit_configs, "Swordsman unit config not found"

        # Verify swordsman has valid attributes
        swordsman = unit_configs["swordsman"]
        assert swordsman.type == "swordsman"
        assert swordsman.category == "infantry"
        assert swordsman.max_health > 0
        assert swordsman.attack >= 0
        assert swordsman.defense >= 0


class TestComponentConfig:
    """Tests for ComponentConfig Pydantic model."""

    def test_valid_component_config(self) -> None:
        """Test creating a valid component configuration."""
        config = ComponentConfig(
            type="market",
            name="Market",
            cost_gold=100,
            production={"gold": 10},
            support_contribution=0,
            build_time=0,
        )

        assert config.type == "market"
        assert config.name == "Market"
        assert config.cost_gold == 100
        assert config.production == {"gold": 10}
        assert config.support_contribution == 0
        assert config.build_time == 0

    def test_component_config_with_defaults(self) -> None:
        """Test component config with default values."""
        config = ComponentConfig(
            type="barracks",
            name="Barracks",
            cost_gold=150,
        )

        assert config.production == {}
        assert config.support_contribution == 0
        assert config.build_time == 0

    def test_component_config_with_support(self) -> None:
        """Test component that provides support."""
        config = ComponentConfig(
            type="temple",
            name="Temple",
            cost_gold=200,
            support_contribution=2,
        )

        assert config.support_contribution == 2

    def test_component_config_invalid_zero_cost(self) -> None:
        """Test that zero cost_gold is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ComponentConfig(
                type="invalid",
                name="Invalid Component",
                cost_gold=0,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("cost_gold",) for error in errors)

    def test_component_config_invalid_negative_cost(self) -> None:
        """Test that negative cost_gold is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ComponentConfig(
                type="invalid",
                name="Invalid Component",
                cost_gold=-100,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("cost_gold",) for error in errors)

    def test_component_config_invalid_negative_support(self) -> None:
        """Test that negative support_contribution is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            ComponentConfig(
                type="invalid",
                name="Invalid Component",
                cost_gold=100,
                support_contribution=-1,
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("support_contribution",) for error in errors)


class TestMapConfig:
    """Tests for MapConfig Pydantic model."""

    def test_valid_map_config(self) -> None:
        """Test creating a valid map configuration."""
        terrain = [
            ["plains", "plains", "forest"],
            ["plains", "water", "plains"],
            ["mountain", "plains", "plains"],
        ]

        config = MapConfig(
            width=3,
            height=3,
            terrain=terrain,
        )

        assert config.width == 3
        assert config.height == 3
        assert config.terrain == terrain

    def test_map_config_with_resource_nodes(self) -> None:
        """Test map config with resource nodes."""
        from vibe_game.config.loader import ResourceNodeConfig

        terrain = [["plains", "forest"], ["plains", "plains"]]
        resource_nodes = [
            ResourceNodeConfig(position=(0, 1), resource_type="wood"),
            ResourceNodeConfig(position=(1, 1), resource_type="stone"),
        ]

        config = MapConfig(
            width=2,
            height=2,
            terrain=terrain,
            resource_nodes=resource_nodes,
        )

        assert len(config.resource_nodes) == 2
        assert config.resource_nodes[0].position == (0, 1)
        assert config.resource_nodes[0].resource_type == "wood"

    def test_map_config_invalid_zero_width(self) -> None:
        """Test that zero width is rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MapConfig(
                width=0,
                height=5,
                terrain=[[]],
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("width",) for error in errors)

    def test_map_config_invalid_negative_dimensions(self) -> None:
        """Test that negative dimensions are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            MapConfig(
                width=-5,
                height=-5,
                terrain=[[]],
            )

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("width",) or error["loc"] == ("height",) for error in errors)


class TestGameRulesConfig:
    """Tests for GameRulesConfig Pydantic model."""

    def test_valid_game_rules_config(self) -> None:
        """Test creating a valid game rules configuration."""
        config = GameRulesConfig()

        # Check that all nested configs exist with defaults
        assert config.economy is not None
        assert config.combat is not None
        assert config.zones is not None
        assert config.settlements is not None
        assert config.ai is not None

    def test_game_rules_config_economy_defaults(self) -> None:
        """Test economy rules default values."""
        config = GameRulesConfig()

        assert config.economy.starting_gold == 1000
        assert isinstance(config.economy.starting_resources, dict)
        assert 0.0 <= config.economy.shortfall_penalty_multiplier <= 1.0

    def test_game_rules_config_zones_defaults(self) -> None:
        """Test zone rules default values."""
        config = GameRulesConfig()

        assert config.zones.zoc_base_radius > 0
        assert config.zones.zos_base_radius > 0
        assert config.zones.zop_base_radius > 0

    def test_game_rules_config_custom_values(self) -> None:
        """Test creating game rules with custom values."""
        from vibe_game.config.loader import EconomyRulesConfig

        config = GameRulesConfig(
            economy=EconomyRulesConfig(starting_gold=2000),
        )

        assert config.economy.starting_gold == 2000


class TestLoadConfig:
    """Tests for load_config() function."""

    def test_load_valid_yaml_file(self) -> None:
        """Test loading a valid YAML configuration file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(
                """
type: swordsman
name: Swordsman
category: infantry
max_health: 100
attack: 10
defense: 8
upkeep:
  wood: 1
  iron: 1
"""
            )
            f.flush()
            temp_path = Path(f.name)

        try:
            config = load_config(temp_path, UnitConfig)
            assert isinstance(config, UnitConfig)
            assert config.type == "swordsman"
            assert config.name == "Swordsman"
            assert config.max_health == 100
        finally:
            temp_path.unlink()

    def test_load_config_file_not_found(self) -> None:
        """Test ConfigurationError when file doesn't exist."""
        with pytest.raises(ConfigurationError) as exc_info:
            load_config(Path("/nonexistent/file.yaml"), UnitConfig)

        assert "not found" in str(exc_info.value).lower()

    def test_load_config_invalid_yaml(self) -> None:
        """Test ConfigurationError on YAML parse error."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("invalid: yaml: syntax: [unclosed")
            f.flush()
            temp_path = Path(f.name)

        try:
            with pytest.raises(ConfigurationError) as exc_info:
                load_config(temp_path, UnitConfig)

            assert "parse" in str(exc_info.value).lower() or "yaml" in str(exc_info.value).lower()
        finally:
            temp_path.unlink()

    def test_load_config_validation_failure(self) -> None:
        """Test ConfigurationError on validation failure."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(
                """
type: invalid_unit
name: Invalid
category: infantry
max_health: -10
attack: 10
defense: 5
"""
            )
            f.flush()
            temp_path = Path(f.name)

        try:
            with pytest.raises(ConfigurationError) as exc_info:
                load_config(temp_path, UnitConfig)

            assert "validation" in str(exc_info.value).lower()
        finally:
            temp_path.unlink()


class TestLoadAllUnitsAndComponents:
    """Tests for load_all_units() and load_all_components()."""

    def test_load_all_units_from_directory(self) -> None:
        """Test loading multiple unit files from a directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            units_dir = Path(tmpdir)

            # Create first unit file
            unit1_file = units_dir / "infantry.yaml"
            unit1_file.write_text(
                """
- type: swordsman
  name: Swordsman
  category: infantry
  max_health: 100
  attack: 10
  defense: 8
- type: spearman
  name: Spearman
  category: infantry
  max_health: 150
  attack: 20
  defense: 15
"""
            )

            # Create second unit file
            unit2_file = units_dir / "pikeman.yaml"
            unit2_file.write_text(
                """
type: pikeman
name: Pikeman
category: infantry
max_health: 80
attack: 15
defense: 5
"""
            )

            units = load_all_units(units_dir)

            assert len(units) == 3
            assert "swordsman" in units
            assert "spearman" in units
            assert "pikeman" in units

    def test_load_all_units_duplicate_detection(self) -> None:
        """Test that duplicate unit types are detected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            units_dir = Path(tmpdir)

            # Create two files with duplicate type
            (units_dir / "unit1.yaml").write_text(
                """
type: swordsman
name: Swordsman
category: infantry
max_health: 100
attack: 10
defense: 8
"""
            )

            (units_dir / "unit2.yaml").write_text(
                """
type: swordsman
name: Another Swordsman
category: infantry
max_health: 120
attack: 12
defense: 10
"""
            )

            with pytest.raises(ConfigurationError) as exc_info:
                load_all_units(units_dir)

            assert "duplicate" in str(exc_info.value).lower()
            assert "swordsman" in str(exc_info.value).lower()

    def test_load_all_units_directory_not_found(self) -> None:
        """Test ConfigurationError when directory doesn't exist."""
        with pytest.raises(ConfigurationError) as exc_info:
            load_all_units(Path("/nonexistent/directory"))

        assert "not found" in str(exc_info.value).lower()

    def test_load_all_components_from_directory(self) -> None:
        """Test loading multiple component files from a directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            components_dir = Path(tmpdir)

            # Create component file
            comp_file = components_dir / "economy.yaml"
            comp_file.write_text(
                """
- type: market
  name: Market
  cost_gold: 100
  production:
    gold: 10
- type: mine
  name: Mine
  cost_gold: 150
  production:
    wood: 5
    stone: 3
"""
            )

            components = load_all_components(components_dir)

            assert len(components) == 2
            assert "market" in components
            assert "mine" in components
            assert components["market"].cost_gold == 100
            assert components["mine"].production == {"wood": 5, "stone": 3}

    def test_load_all_components_duplicate_detection(self) -> None:
        """Test that duplicate component types are detected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            components_dir = Path(tmpdir)

            # Create two files with duplicate type
            (components_dir / "comp1.yaml").write_text(
                """
type: market
name: Market
cost_gold: 100
"""
            )

            (components_dir / "comp2.yaml").write_text(
                """
type: market
name: Another Market
cost_gold: 150
"""
            )

            with pytest.raises(ConfigurationError) as exc_info:
                load_all_components(components_dir)

            assert "duplicate" in str(exc_info.value).lower()
            assert "market" in str(exc_info.value).lower()
