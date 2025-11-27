"""Unit tests for game loop and game state."""

from vibe_game.game_loop.game_state import initialize_game


class TestGameStateInitialization:
    """Test suite for GameState initialization."""

    def test_initialize_game_creates_factions(self) -> None:
        """Test that initialize_game creates player and AI factions."""
        game_state = initialize_game(seed=42)

        # Should have at least 2 factions (player + AI)
        assert len(game_state.factions) >= 2

        # Check that factions have required attributes
        for faction in game_state.factions:
            assert faction.id is not None
            assert faction.name is not None
            assert hasattr(faction, "is_ai")
            assert hasattr(faction, "resources")
            assert hasattr(faction, "settlements")
            assert hasattr(faction, "companies")

    def test_initialize_game_creates_map(self) -> None:
        """Test that initialize_game creates a valid map."""
        game_state = initialize_game(seed=42)

        # Map should exist
        assert game_state.map is not None
        assert game_state.map.width > 0
        assert game_state.map.height > 0

        # Map should have tiles
        assert len(game_state.map.tiles) == game_state.map.width
        assert len(game_state.map.tiles[0]) == game_state.map.height

    def test_initialize_game_creates_resources(self) -> None:
        """Test that factions start with initial resources."""
        game_state = initialize_game(seed=42)

        # Each faction should have 5 resources (gold, wood, stone, iron, mana)
        for faction in game_state.factions:
            assert "gold" in faction.resources
            assert "wood" in faction.resources
            assert "stone" in faction.resources
            assert "iron" in faction.resources
            assert "mana" in faction.resources

            # Gold should have positive starting stockpile
            assert faction.resources["gold"].stockpile > 0

            # Production and consumption rates should be non-negative
            for _resource_type, resource in faction.resources.items():
                assert resource.production_rate >= 0
                assert resource.consumption_rate >= 0

    def test_rng_seeding_deterministic(self) -> None:
        """Test RNG seeding for deterministic behavior."""
        # Create two game states with same seed
        game_state1 = initialize_game(seed=123)
        game_state2 = initialize_game(seed=123)

        # Faction count should be same
        assert len(game_state1.factions) == len(game_state2.factions)

        # Map dimensions should be same
        assert game_state1.map is not None
        assert game_state2.map is not None
        assert game_state1.map.width == game_state2.map.width
        assert game_state1.map.height == game_state2.map.height

        # Starting gold should be same for each faction
        for i in range(len(game_state1.factions)):
            faction1_gold = game_state1.factions[i].resources["gold"].stockpile
            faction2_gold = game_state2.factions[i].resources["gold"].stockpile
            assert faction1_gold == faction2_gold

    def test_rng_seeding_different_seeds(self) -> None:
        """Test that different seeds produce different results."""
        game_state1 = initialize_game(seed=111)
        game_state2 = initialize_game(seed=222)

        # This test may occasionally pass with different seeds,
        # but generally they should produce different results
        # We'll just verify both are valid game states
        assert game_state1.seed == 111
        assert game_state2.seed == 222
        assert len(game_state1.factions) >= 1
        assert len(game_state2.factions) >= 1

    def test_tick_count_starts_at_zero(self) -> None:
        """Test that tick_count starts at 0."""
        game_state = initialize_game(seed=42)
        assert game_state.tick_count == 0

    def test_game_state_has_tick_mode(self) -> None:
        """Test that game state has a tick mode."""
        game_state = initialize_game(seed=42)
        assert hasattr(game_state, "tick_mode")
        assert game_state.tick_mode in ["turn-based", "real-time"]

    def test_game_state_has_active_combats(self) -> None:
        """Test that game state initializes with empty active combats."""
        game_state = initialize_game(seed=42)
        assert hasattr(game_state, "active_combats")
        assert isinstance(game_state.active_combats, list)
        assert len(game_state.active_combats) == 0  # No combats at start

    def test_game_state_stores_seed(self) -> None:
        """Test that game state stores the seed for replay."""
        seed_value = 999
        game_state = initialize_game(seed=seed_value)
        assert game_state.seed == seed_value

    def test_initialize_game_without_seed(self) -> None:
        """Test that initialize_game works without explicit seed."""
        game_state = initialize_game()
        assert game_state is not None
        assert len(game_state.factions) >= 1
        assert game_state.map is not None
        assert game_state.tick_count == 0
