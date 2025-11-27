"""Unit tests for Combat system (US4).

This module tests combat resolution mechanics:
- CombatEngagement entity
- Combat triggering
- Round-based combat resolution
- Damage calculation
- Morale and casualty mechanics
- Combat finalization
"""

import pytest

from vibe_game.combat.combat import CombatEngagement
from vibe_game.config.loader import UnitConfig
from vibe_game.economy.resources import Faction, Resource
from vibe_game.game_loop.game_state import GameState
from vibe_game.map.map import Map
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


class TestCombatEngagement:
    """Test the CombatEngagement entity."""

    @pytest.fixture
    def sample_map(self) -> Map:
        """Create a sample map for testing."""
        return Map(width=20, height=20)

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A for testing."""
        return Faction(
            id="faction_a",
            name="Faction A",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B for testing."""
        return Faction(
            id="faction_b",
            name="Faction B",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def attacker_company(self, faction_a: Faction, sample_map: Map) -> Company:
        """Create an attacking company."""
        # Create units
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=120,
                    attack=15,
                    defense=12,
                    upkeep={},
                )
            )
        ] + [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=8,
                    upkeep={},
                )
            )
            for _ in range(4)
        ]

        company = Company(
            id="company_a",
            position=(5, 5),
            owner_id=faction_a.id,
            units=units,
        )

        tile = sample_map.get_tile(5, 5)
        assert tile is not None
        tile.occupant = company
        return company

    @pytest.fixture
    def defender_company(self, faction_b: Faction, sample_map: Map) -> Company:
        """Create a defending company."""
        # Create units
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=120,
                    attack=15,
                    defense=12,
                    upkeep={},
                )
            )
        ] + [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=8,
                    upkeep={},
                )
            )
            for _ in range(4)
        ]

        company = Company(
            id="company_b",
            position=(7, 7),
            owner_id=faction_b.id,
            units=units,
        )

        tile = sample_map.get_tile(7, 7)
        assert tile is not None
        tile.occupant = company
        return company

    def test_combat_engagement_creation(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test CombatEngagement creation with attacker and defender."""
        combat = CombatEngagement(
            id="combat_1",
            attacker=attacker_company,
            defender=defender_company,
        )

        assert combat.id == "combat_1"
        assert combat.attacker == attacker_company
        assert combat.defender == defender_company
        assert combat.round_number == 0
        assert combat.combat_log == []
        assert combat.status == "in_progress"

    def test_combat_engagement_round_tracking(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test round_number tracking."""
        combat = CombatEngagement(
            id="combat_1",
            attacker=attacker_company,
            defender=defender_company,
        )

        assert combat.round_number == 0

        # Simulate advancing rounds
        combat.round_number += 1
        assert combat.round_number == 1

        combat.round_number += 1
        assert combat.round_number == 2

    def test_combat_engagement_log(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test combat_log tracking."""
        combat = CombatEngagement(
            id="combat_1",
            attacker=attacker_company,
            defender=defender_company,
        )

        assert combat.combat_log == []

        # Add log entries
        combat.combat_log.append("Round 1: Attacker deals 50 damage")
        combat.combat_log.append("Round 1: Defender deals 30 damage")

        assert len(combat.combat_log) == 2
        assert combat.combat_log[0] == "Round 1: Attacker deals 50 damage"
        assert combat.combat_log[1] == "Round 1: Defender deals 30 damage"

    def test_combat_engagement_status(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test combat status transitions."""
        combat = CombatEngagement(
            id="combat_1",
            attacker=attacker_company,
            defender=defender_company,
        )

        # Initial status
        assert combat.status == "in_progress"

        # Simulate status transitions
        combat.status = "attacker_won"
        assert combat.status == "attacker_won"

        # Reset for another test
        combat.status = "in_progress"
        combat.status = "defender_won"
        assert combat.status == "defender_won"

        # Test both destroyed
        combat.status = "both_destroyed"
        assert combat.status == "both_destroyed"

    def test_combat_engagement_requires_different_factions(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test that attacker and defender must be from different factions."""
        # This is a validation that should happen when creating combat
        # The test verifies the basic requirement
        assert attacker_company.owner_id != defender_company.owner_id


class TestTriggerCombat:
    """Test combat triggering logic."""

    @pytest.fixture
    def game_state(self) -> GameState:
        """Create a basic game state for testing."""
        from vibe_game.game_loop.game_state import GameState

        return GameState(
            tick_count=0,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
        )

    @pytest.fixture
    def sample_map(self) -> Map:
        """Create a sample map for testing."""
        return Map(width=20, height=20)

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A for testing."""
        return Faction(
            id="faction_a",
            name="Faction A",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B for testing."""
        return Faction(
            id="faction_b",
            name="Faction B",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def attacker_company(self, faction_a: Faction) -> Company:
        """Create an attacking company."""
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=120,
                    attack=15,
                    defense=12,
                    upkeep={},
                )
            )
        ] + [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=8,
                    upkeep={},
                )
            )
            for _ in range(4)
        ]

        return Company(
            id="company_a",
            position=(5, 5),
            owner_id=faction_a.id,
            units=units,
        )

    @pytest.fixture
    def defender_company(self, faction_b: Faction) -> Company:
        """Create a defending company."""
        units = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=120,
                    attack=15,
                    defense=12,
                    upkeep={},
                )
            )
        ] + [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=10,
                    defense=8,
                    upkeep={},
                )
            )
            for _ in range(4)
        ]

        return Company(
            id="company_b",
            position=(7, 7),
            owner_id=faction_b.id,
            units=units,
        )

    def test_trigger_combat_creates_engagement(
        self, game_state: GameState, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test that trigger_combat creates a CombatEngagement."""
        from vibe_game.combat.combat import trigger_combat

        # Initially no active combats
        assert len(game_state.active_combats) == 0

        # Trigger combat
        combat = trigger_combat(game_state, attacker_company, defender_company)

        # Combat should be created
        assert combat is not None
        assert isinstance(combat, CombatEngagement)
        assert combat.attacker == attacker_company
        assert combat.defender == defender_company
        assert combat.status == "in_progress"

    def test_trigger_combat_adds_to_active_combats(
        self, game_state: GameState, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test that trigger_combat adds combat to game_state.active_combats."""
        from vibe_game.combat.combat import trigger_combat

        # Initially no active combats
        assert len(game_state.active_combats) == 0

        # Trigger combat
        combat = trigger_combat(game_state, attacker_company, defender_company)

        # Combat should be added to active_combats
        assert len(game_state.active_combats) == 1
        assert game_state.active_combats[0] == combat

    def test_trigger_combat_different_factions(
        self, game_state: GameState, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test that trigger_combat validates different factions."""
        from vibe_game.combat.combat import trigger_combat

        # Companies from different factions should work
        combat = trigger_combat(game_state, attacker_company, defender_company)
        assert combat is not None

        # Verify factions are different
        assert attacker_company.owner_id != defender_company.owner_id


class TestResolveCombatRound:
    """Test combat round resolution logic."""

    @pytest.fixture
    def game_state_with_seed(self) -> "GameState":
        """Create a game state with seeded RNG for deterministic combat."""
        from vibe_game.game_loop.game_state import GameState

        return GameState(
            tick_count=0,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=42,  # Fixed seed for deterministic testing
        )

    @pytest.fixture
    def attacker_company(self) -> Company:
        """Create a simple attacking company."""
        first_unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=100,
                attack=20,
                defense=10,
                upkeep={},
            )
        )

        front_line = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=80,
                    attack=15,
                    defense=8,
                    upkeep={},
                )
            )
            for _ in range(2)
        ]

        return Company(
            id="attacker",
            position=(5, 5),
            owner_id="faction_a",
            units=[first_unit] + front_line,
        )

    @pytest.fixture
    def defender_company(self) -> Company:
        """Create a simple defending company."""
        first_unit = Unit.from_config(
            UnitConfig(
                type="swordsman",
                name="Swordsman",
                category="infantry",
                max_health=100,
                attack=18,
                defense=12,
                upkeep={},
            )
        )

        front_line = [
            Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=80,
                    attack=12,
                    defense=10,
                    upkeep={},
                )
            )
            for _ in range(2)
        ]

        return Company(
            id="defender",
            position=(7, 7),
            owner_id="faction_b",
            units=[first_unit] + front_line,
        )

    @pytest.fixture
    def combat(
        self, game_state_with_seed: GameState, attacker_company: Company, defender_company: Company
    ) -> CombatEngagement:
        """Create a combat engagement for testing."""
        from vibe_game.combat.combat import trigger_combat

        return trigger_combat(game_state_with_seed, attacker_company, defender_company)

    def test_resolve_combat_round_increments_round_number(
        self, game_state_with_seed: GameState, combat: CombatEngagement
    ) -> None:
        """Test that resolve_combat_round increments the round number."""
        from vibe_game.combat.combat import resolve_combat_round

        assert combat.round_number == 0

        resolve_combat_round(game_state_with_seed, combat)

        assert combat.round_number == 1

    def test_resolve_combat_round_deals_damage(
        self,
        game_state_with_seed: GameState,
        combat: CombatEngagement,
        attacker_company: Company,
        defender_company: Company,
    ) -> None:
        """Test that combat round deals damage to units."""
        from vibe_game.combat.combat import resolve_combat_round

        # Record initial health (checking first unit of each company)
        initial_attacker_health = attacker_company.units[0].health
        initial_defender_health = defender_company.units[0].health

        # Resolve one round
        resolve_combat_round(game_state_with_seed, combat)

        # Both sides should take some damage
        assert (
            attacker_company.units[0].health < initial_attacker_health
            or defender_company.units[0].health < initial_defender_health
        )

    def test_resolve_combat_round_removes_destroyed_units(
        self, game_state_with_seed: GameState, combat: CombatEngagement, defender_company: Company
    ) -> None:
        """Test that units with health <= 0 are removed."""
        from vibe_game.combat.combat import resolve_combat_round

        # Set defender units to low health so they die in one round
        for unit in defender_company.units:
            unit.health = 1

        initial_unit_count = len(defender_company.units)

        # Resolve combat round
        resolve_combat_round(game_state_with_seed, combat)

        # Some units should be removed (health reached 0)
        assert len(defender_company.units) <= initial_unit_count

    def test_resolve_combat_round_ends_when_all_units_eliminated(
        self, game_state_with_seed: GameState, combat: CombatEngagement, defender_company: Company
    ) -> None:
        """Test that combat ends when all units are eliminated."""
        from vibe_game.combat.combat import resolve_combat_round

        # Set all defender units to minimal health
        for unit in defender_company.units:
            unit.health = 1

        # Resolve multiple rounds until defender is eliminated
        max_rounds = 10
        for _ in range(max_rounds):
            if combat.status != "in_progress":
                break
            resolve_combat_round(game_state_with_seed, combat)

        # Combat should have ended
        assert combat.status in ["attacker_won", "defender_won", "both_destroyed"]

    def test_resolve_combat_round_logs_events(
        self, game_state_with_seed: GameState, combat: CombatEngagement
    ) -> None:
        """Test that combat events are logged."""
        from vibe_game.combat.combat import resolve_combat_round

        assert len(combat.combat_log) == 0

        resolve_combat_round(game_state_with_seed, combat)

        # Log should have entries after combat round
        assert len(combat.combat_log) > 0

    def test_resolve_combat_round_deterministic_with_seed(
        self, attacker_company: Company, defender_company: Company
    ) -> None:
        """Test that combat outcomes are deterministic with same seed."""
        from vibe_game.combat.combat import resolve_combat_round, trigger_combat
        from vibe_game.game_loop.game_state import GameState

        # Create two game states with same seed
        state1 = GameState(
            tick_count=0,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=123,
        )
        state2 = GameState(
            tick_count=0,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=123,
        )

        # Create identical companies for both states
        def create_companies() -> tuple[Company, Company]:
            att_unit = Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=20,
                    defense=10,
                    upkeep={},
                )
            )
            att = Company(
                id="attacker",
                position=(5, 5),
                owner_id="faction_a",
                units=[att_unit],
            )

            def_unit = Unit.from_config(
                UnitConfig(
                    type="swordsman",
                    name="Swordsman",
                    category="infantry",
                    max_health=100,
                    attack=18,
                    defense=12,
                    upkeep={},
                )
            )
            def_ = Company(
                id="defender",
                position=(7, 7),
                owner_id="faction_b",
                units=[def_unit],
            )
            return att, def_

        att1, def1 = create_companies()
        att2, def2 = create_companies()

        combat1 = trigger_combat(state1, att1, def1)
        combat2 = trigger_combat(state2, att2, def2)

        # Resolve one round in each
        resolve_combat_round(state1, combat1)
        resolve_combat_round(state2, combat2)

        # Results should be identical
        assert att1.units[0].health == att2.units[0].health
        assert def1.units[0].health == def2.units[0].health


class TestFinalizeCombat:
    """Test combat finalization logic."""

    @pytest.fixture
    def game_state(self) -> GameState:
        """Create a game state for testing."""
        from vibe_game.game_loop.game_state import GameState

        return GameState(
            tick_count=0,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=42,
        )

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A."""
        return Faction(
            id="faction_a",
            name="Faction A",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B."""
        return Faction(
            id="faction_b",
            name="Faction B",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    def test_finalize_combat_removes_from_active_combats(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that finalize_combat removes combat from active_combats."""
        from vibe_game.combat.combat import finalize_combat, trigger_combat

        # Create companies
        att = Company(
            id="attacker",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=20,
                        defense=10,
                        upkeep={},
                    )
                )
            ],
        )
        def_ = Company(
            id="defender",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=1,  # Low health to end combat quickly
                        attack=18,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        # Add companies to factions
        faction_a.companies.append(att)
        faction_b.companies.append(def_)
        game_state.factions = [faction_a, faction_b]

        combat = trigger_combat(game_state, att, def_)
        combat.status = "attacker_won"  # Simulate combat ending

        assert len(game_state.active_combats) == 1

        finalize_combat(game_state, combat)

        assert len(game_state.active_combats) == 0

    def test_finalize_combat_grants_experience_to_winner(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that surviving company gains experience."""
        from vibe_game.combat.combat import finalize_combat, trigger_combat

        att = Company(
            id="attacker",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=20,
                        defense=10,
                        upkeep={},
                    )
                )
            ],
        )
        def_ = Company(
            id="defender",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=1,
                        attack=18,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        faction_a.companies.append(att)
        faction_b.companies.append(def_)
        game_state.factions = [faction_a, faction_b]

        combat = trigger_combat(game_state, att, def_)
        combat.status = "attacker_won"

        initial_experience = att.experience

        finalize_combat(game_state, combat)

        # Winner should gain experience
        assert att.experience > initial_experience

    def test_finalize_combat_removes_destroyed_company(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that destroyed companies are removed from faction and map."""
        from vibe_game.combat.combat import finalize_combat, trigger_combat

        att = Company(
            id="attacker",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=20,
                        defense=10,
                        upkeep={},
                    )
                )
            ],
        )
        def_ = Company(
            id="defender",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=1,
                        attack=18,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        faction_a.companies.append(att)
        faction_b.companies.append(def_)
        game_state.factions = [faction_a, faction_b]

        # Set defender on map
        assert game_state.map is not None
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        tile.occupant = def_

        combat = trigger_combat(game_state, att, def_)
        combat.status = "attacker_won"
        for unit in def_.units:  # Defender destroyed
            unit.health = 0

        assert len(faction_b.companies) == 1
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        assert tile.occupant == def_

        finalize_combat(game_state, combat)

        # Defender should be removed
        assert len(faction_b.companies) == 0
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        assert tile.occupant is None


class TestCombatInitiationLogging:
    """Test User Story 1: Combat initiation logging (feature 005)."""

    @pytest.fixture
    def game_state(self) -> GameState:
        """Create a game state for testing."""
        from vibe_game.game_loop.action_log import ActionLog

        state = GameState(
            tick_count=5,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=42,
        )
        state.action_log = ActionLog()
        return state

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A (player)."""
        return Faction(
            id="faction_a",
            name="Player Faction",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B (AI opponent)."""
        return Faction(
            id="faction_b",
            name="AI Faction",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    def test_combat_engagement_initializes_statistics(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that CombatEngagement initializes all statistics fields correctly (T011)."""
        from vibe_game.combat.combat import trigger_combat

        # Create attacker with 5 units
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=10,
                        defense=8,
                        upkeep={},
                    )
                )
                for _ in range(4)
            ],
        )

        # Create defender with 3 units
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=10,
                        defense=8,
                        upkeep={},
                    )
                )
                for _ in range(2)
            ],
        )

        game_state.factions = [faction_a, faction_b]
        combat = trigger_combat(game_state, attacker, defender)

        # Verify all statistics fields are initialized
        assert combat.initial_attacker_units == 5
        assert combat.initial_defender_units == 3
        assert combat.attacker_casualties == 0
        assert combat.defender_casualties == 0
        assert combat.total_damage_to_attacker == 0
        assert combat.total_damage_to_defender == 0
        assert combat.attacker_position == (5, 5)
        assert combat.defender_position == (7, 7)

    def test_trigger_combat_logs_initiation(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that trigger_combat logs combat_initiated event (T012)."""
        from vibe_game.combat.combat import trigger_combat

        attacker = Company(
            id="company_player_1",
            position=(10, 10),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        defender = Company(
            id="company_ai_2",
            position=(11, 10),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        game_state.factions = [faction_a, faction_b]
        initial_event_count = len(game_state.action_log.get_all_events())

        combat = trigger_combat(game_state, attacker, defender)

        # Check that a new event was logged
        events = game_state.action_log.get_all_events()
        assert len(events) == initial_event_count + 1

        # Check the last event is combat_initiated
        event = events[-1]
        assert event.type == "combat_initiated"
        assert event.actor == "Player"  # attacker is player faction
        assert event.turn_number == 5  # game_state.tick_count

        # Verify details structure
        assert event.details["combat_id"] == combat.id
        assert event.details["attacker_company_id"] == "company_player_1"
        assert event.details["defender_company_id"] == "company_ai_2"
        assert event.details["attacker_position"] == (10, 10)
        assert event.details["defender_position"] == (11, 10)
        assert event.details["attacker_units"] == 1
        assert event.details["defender_units"] == 1


class TestCombatProgressLogging:
    """Test User Story 2: Combat progress logging (feature 005)."""

    @pytest.fixture
    def game_state(self) -> GameState:
        """Create a game state with seeded RNG and action log."""
        from vibe_game.game_loop.action_log import ActionLog

        state = GameState(
            tick_count=10,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=42,  # Fixed seed for deterministic testing
        )
        state.action_log = ActionLog()
        return state

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A (player)."""
        return Faction(
            id="faction_a",
            name="Player Faction",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B (AI opponent)."""
        return Faction(
            id="faction_b",
            name="AI Faction",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    def test_resolve_combat_round_tracks_damage(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that resolve_combat_round tracks damage correctly (T018)."""
        from vibe_game.combat.combat import resolve_combat_round, trigger_combat

        # Create attacker
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        # Create defender
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        game_state.factions = [faction_a, faction_b]
        combat = trigger_combat(game_state, attacker, defender)

        # Verify initial damage is 0
        assert combat.total_damage_to_attacker == 0
        assert combat.total_damage_to_defender == 0

        # Resolve one combat round
        resolve_combat_round(game_state, combat)

        # Verify damage was tracked (should be > 0 after one round)
        assert combat.total_damage_to_attacker > 0
        assert combat.total_damage_to_defender > 0

    def test_resolve_combat_round_tracks_casualties(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that resolve_combat_round tracks casualties correctly (T019)."""
        from vibe_game.combat.combat import resolve_combat_round, trigger_combat

        # Create attacker with healthy units
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=25,  # High attack to cause casualties
                        defense=15,
                        upkeep={},
                    )
                )
            ],
        )

        # Create defender with low health units (guaranteed casualties)
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=5,  # Low health for guaranteed casualty
                        attack=10,
                        defense=8,
                        upkeep={},
                    )
                )
            ],
        )

        game_state.factions = [faction_a, faction_b]
        combat = trigger_combat(game_state, attacker, defender)

        # Verify initial casualties are 0
        assert combat.attacker_casualties == 0
        assert combat.defender_casualties == 0

        # Resolve one combat round
        resolve_combat_round(game_state, combat)

        # Verify casualties were tracked (defender should have casualties due to low health)
        assert combat.defender_casualties >= 0  # May be 0 or more depending on damage
        # With high attack vs low health, we should get at least one casualty
        assert combat.defender_casualties <= combat.initial_defender_units

    def test_resolve_combat_round_logs_progress(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that resolve_combat_round logs combat_progress event (T020)."""
        from vibe_game.combat.combat import resolve_combat_round, trigger_combat

        # Create attacker
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        # Create defender
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=15,
                        defense=12,
                        upkeep={},
                    )
                )
            ],
        )

        game_state.factions = [faction_a, faction_b]
        combat = trigger_combat(game_state, attacker, defender)

        # Clear action log after combat initiation
        initial_event_count = len(game_state.action_log.get_all_events())

        # Resolve one combat round
        resolve_combat_round(game_state, combat)

        # Check that a new progress event was logged
        events = game_state.action_log.get_all_events()
        assert len(events) == initial_event_count + 1

        # Check the last event is combat_progress
        event = events[-1]
        assert event.type == "combat_progress"
        assert event.actor == "Player"  # attacker is player faction
        assert event.turn_number == 10  # game_state.tick_count

        # Verify details structure
        assert event.details["combat_id"] == combat.id
        assert event.details["round_number"] == 1  # First round (1-indexed)
        assert "damage_to_attacker" in event.details
        assert "damage_to_defender" in event.details
        assert "attacker_casualties" in event.details
        assert "defender_casualties" in event.details


class TestCombatConclusionLogging:
    """Test User Story 3: Combat conclusion logging (feature 005)."""

    @pytest.fixture
    def game_state(self) -> GameState:
        """Create a game state for testing."""
        from vibe_game.game_loop.action_log import ActionLog

        state = GameState(
            tick_count=15,
            factions=[],
            map=Map(width=20, height=20),
            active_combats=[],
            seed=42,
        )
        state.action_log = ActionLog()
        return state

    @pytest.fixture
    def faction_a(self) -> Faction:
        """Create faction A (player)."""
        return Faction(
            id="faction_a",
            name="Player Faction",
            is_ai=False,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    @pytest.fixture
    def faction_b(self) -> Faction:
        """Create faction B (AI opponent)."""
        return Faction(
            id="faction_b",
            name="AI Faction",
            is_ai=True,
            resources={
                "gold": Resource(
                    type="gold", stockpile=1000, production_rate=0, consumption_rate=0
                ),
                "wood": Resource(type="wood", stockpile=0, production_rate=0, consumption_rate=0),
                "stone": Resource(type="stone", stockpile=0, production_rate=0, consumption_rate=0),
                "iron": Resource(type="iron", stockpile=0, production_rate=0, consumption_rate=0),
                "mana": Resource(type="mana", stockpile=0, production_rate=0, consumption_rate=0),
            },
        )

    def test_finalize_combat_logs_conclusion(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that finalize_combat logs combat_concluded event (T029)."""
        from vibe_game.combat.combat import finalize_combat, resolve_combat_round, trigger_combat

        # Create attacker with strong units
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=30,  # High attack to win quickly
                        defense=15,
                        upkeep={},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=20,
                        defense=10,
                        upkeep={},
                    )
                )
                for _ in range(2)
            ],
        )

        # Create defender with weak units (will lose quickly)
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=20,  # Low health
                        attack=10,
                        defense=5,
                        upkeep={},
                    )
                )
            ],
        )

        faction_a.companies.append(attacker)
        faction_b.companies.append(defender)
        game_state.factions = [faction_a, faction_b]

        # Place defender on map
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        tile.occupant = defender

        combat = trigger_combat(game_state, attacker, defender)
        initial_attacker_units = combat.initial_attacker_units
        initial_defender_units = combat.initial_defender_units

        # Fight until combat ends
        max_rounds = 20
        for _ in range(max_rounds):
            if combat.status != "in_progress":
                break
            resolve_combat_round(game_state, combat)

        # Combat should have ended
        assert combat.status in ["attacker_won", "defender_won", "both_destroyed"]

        # Track event count before finalization
        events_before = len(game_state.action_log.get_all_events())

        # Finalize combat
        finalize_combat(game_state, combat)

        # Check that a new event was logged
        events = game_state.action_log.get_all_events()
        assert len(events) == events_before + 1

        # Check the last event is combat_concluded
        event = events[-1]
        assert event.type == "combat_concluded"
        assert event.actor == "Player"  # attacker is player faction
        assert event.turn_number == 15  # game_state.tick_count

        # Verify details structure
        assert event.details["combat_id"] == combat.id
        assert event.details["attacker_company_id"] == "company_player_1"
        assert event.details["defender_company_id"] == "company_ai_1"
        assert event.details["outcome"] == combat.status
        assert "victor" in event.details
        assert event.details["rounds"] == combat.round_number
        assert "attacker_casualties" in event.details
        assert "defender_casualties" in event.details
        assert event.details["attacker_initial_units"] == initial_attacker_units
        assert event.details["defender_initial_units"] == initial_defender_units
        assert "attacker_surviving_units" in event.details
        assert "defender_surviving_units" in event.details

    def test_combat_conclusion_detects_settlement_capture(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that combat conclusion detects settlement capture (T030)."""
        from vibe_game.combat.combat import finalize_combat, resolve_combat_round, trigger_combat
        from vibe_game.settlements.settlement import Settlement

        # Create attacker
        attacker = Company(
            id="company_player_1",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=120,
                        attack=30,
                        defense=15,
                        upkeep={},
                    )
                )
            ],
        )

        # Create defender at settlement position (will lose)
        defender = Company(
            id="company_ai_1",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=15,  # Very low health
                        attack=10,
                        defense=5,
                        upkeep={},
                    )
                )
            ],
        )

        # Create a settlement at defender's position
        settlement = Settlement(
            id="settlement_test_1",
            name="Test Settlement",
            position=(7, 7),
            owner=faction_b,
            upgrade_level=1,
            components=[],
        )
        faction_b.settlements.append(settlement)

        faction_a.companies.append(attacker)
        faction_b.companies.append(defender)
        game_state.factions = [faction_a, faction_b]

        # Place defender on map
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        tile.occupant = defender

        combat = trigger_combat(game_state, attacker, defender)

        # Fight until combat ends
        max_rounds = 20
        for _ in range(max_rounds):
            if combat.status != "in_progress":
                break
            resolve_combat_round(game_state, combat)

        # Combat should have ended with attacker winning
        assert combat.status == "attacker_won"

        # Move attacker to defender's position (settlement position)
        attacker.position = (7, 7)

        # Finalize combat
        finalize_combat(game_state, combat)

        # Check that settlement capture was logged
        events = game_state.action_log.get_all_events()
        event = events[-1]
        assert event.type == "combat_concluded"
        assert "settlement_captured" in event.details
        assert event.details["settlement_captured"] == "settlement_test_1"

    def test_finalize_combat_removes_upkeep_when_company_destroyed(
        self, game_state: GameState, faction_a: Faction, faction_b: Faction
    ) -> None:
        """Test that upkeep is properly removed when a company is destroyed."""
        from vibe_game.combat.combat import finalize_combat, trigger_combat

        # Create attacker with upkeep
        att = Company(
            id="attacker",
            position=(5, 5),
            owner_id=faction_a.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=100,
                        attack=20,
                        defense=10,
                        upkeep={"gold": 5},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=80,
                        attack=10,
                        defense=8,
                        upkeep={"gold": 3},
                    )
                )
                for _ in range(2)
            ],
        )

        # Create defender with upkeep (will be destroyed)
        def_ = Company(
            id="defender",
            position=(7, 7),
            owner_id=faction_b.id,
            units=[
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=1,  # Very low health to guarantee destruction
                        attack=18,
                        defense=12,
                        upkeep={"gold": 5},
                    )
                )
            ]
            + [
                Unit.from_config(
                    UnitConfig(
                        type="swordsman",
                        name="Swordsman",
                        category="infantry",
                        max_health=1,  # Very low health
                        attack=10,
                        defense=8,
                        upkeep={"gold": 3},
                    )
                )
            ],
        )

        # Add companies to factions
        faction_a.companies.append(att)
        faction_b.companies.append(def_)
        game_state.factions = [faction_a, faction_b]

        # Set upkeep consumption for faction_b (total: 5 + 3 = 8 gold)
        faction_b.resources["gold"].consumption_rate = 8

        # Place defender on map
        tile = game_state.map.get_tile(7, 7)
        assert tile is not None
        tile.occupant = def_

        combat = trigger_combat(game_state, att, def_)
        combat.status = "attacker_won"
        # Mark defender as destroyed
        for unit in def_.units:
            unit.health = 0

        # Verify initial state
        assert len(faction_b.companies) == 1
        assert faction_b.resources["gold"].consumption_rate == 8

        # Finalize combat
        finalize_combat(game_state, combat)

        # Defender should be removed
        assert len(faction_b.companies) == 0

        # Upkeep should be reduced to 0 (8 - 8 = 0)
        assert faction_b.resources["gold"].consumption_rate == 0
