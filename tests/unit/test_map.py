"""Unit tests for map and tile functionality."""

from vibe_game.map.map import Map
from vibe_game.map.tile import Tile


class TestTile:
    """Test suite for Tile class."""

    def test_tile_creation_with_terrain_type(self) -> None:
        """Test creating a tile with terrain type and passable flag."""
        tile = Tile(x=5, y=10, terrain_type="plains")
        assert tile.x == 5
        assert tile.y == 10
        assert tile.terrain_type == "plains"
        assert tile.passable is True
        assert tile.resource_node is None
        assert tile.occupant is None

    def test_tile_water_not_passable(self) -> None:
        """Test that water tiles are not passable."""
        tile = Tile(x=3, y=7, terrain_type="water")
        assert tile.passable is False

    def test_tile_mountain_passable(self) -> None:
        """Test that mountain tiles are passable."""
        tile = Tile(x=2, y=4, terrain_type="mountain")
        assert tile.passable is True

    def test_tile_forest_passable(self) -> None:
        """Test that forest tiles are passable."""
        tile = Tile(x=1, y=1, terrain_type="forest")
        assert tile.passable is True

    def test_tile_with_resource_node(self) -> None:
        """Test tile with resource node."""
        tile = Tile(x=0, y=0, terrain_type="plains")
        tile.resource_node = "wood"
        assert tile.resource_node == "wood"

    def test_tile_occupancy_tracking(self) -> None:
        """Test tile occupancy tracking."""
        tile = Tile(x=5, y=5, terrain_type="plains")
        assert tile.occupant is None

        # Mock occupant (will be replaced with real entity later)
        mock_occupant = {"type": "settlement", "id": "settlement1"}
        tile.occupant = mock_occupant
        assert tile.occupant == mock_occupant

        # Clear occupant
        tile.occupant = None
        assert tile.occupant is None


class TestMap:
    """Test suite for Map class."""

    def test_map_creation_with_width_height(self) -> None:
        """Test creating a map with specified width and height."""
        map_obj = Map(width=10, height=15)
        assert map_obj.width == 10
        assert map_obj.height == 15
        assert len(map_obj.tiles) == 10
        assert len(map_obj.tiles[0]) == 15

    def test_map_tiles_initialized_correctly(self) -> None:
        """Test that all tiles are initialized with correct coordinates."""
        map_obj = Map(width=5, height=5)
        for x in range(5):
            for y in range(5):
                tile = map_obj.tiles[x][y]
                assert tile.x == x
                assert tile.y == y
                assert tile.terrain_type == "plains"  # Default terrain

    def test_get_tile_valid_coordinates(self) -> None:
        """Test get_tile() with valid coordinates."""
        map_obj = Map(width=10, height=10)
        tile = map_obj.get_tile(5, 7)
        assert tile is not None
        assert tile.x == 5
        assert tile.y == 7

    def test_get_tile_boundary_coordinates(self) -> None:
        """Test get_tile() with boundary coordinates."""
        map_obj = Map(width=10, height=10)

        # Top-left corner
        tile = map_obj.get_tile(0, 0)
        assert tile is not None
        assert tile.x == 0
        assert tile.y == 0

        # Bottom-right corner
        tile = map_obj.get_tile(9, 9)
        assert tile is not None
        assert tile.x == 9
        assert tile.y == 9

    def test_get_tile_invalid_coordinates_negative(self) -> None:
        """Test get_tile() with negative coordinates returns None."""
        map_obj = Map(width=10, height=10)
        assert map_obj.get_tile(-1, 5) is None
        assert map_obj.get_tile(5, -1) is None
        assert map_obj.get_tile(-1, -1) is None

    def test_get_tile_invalid_coordinates_out_of_bounds(self) -> None:
        """Test get_tile() with out-of-bounds coordinates returns None."""
        map_obj = Map(width=10, height=10)
        assert map_obj.get_tile(10, 5) is None
        assert map_obj.get_tile(5, 10) is None
        assert map_obj.get_tile(15, 15) is None

    def test_tile_occupancy_updates(self) -> None:
        """Test that tile occupancy can be tracked and updated."""
        map_obj = Map(width=5, height=5)
        tile = map_obj.get_tile(2, 3)
        assert tile is not None

        # Initially no occupant
        assert tile.occupant is None

        # Add occupant
        mock_company = {"type": "company", "id": "company1"}
        tile.occupant = mock_company
        assert tile.occupant == mock_company

        # Verify through map access
        tile_check = map_obj.get_tile(2, 3)
        assert tile_check is not None
        assert tile_check.occupant == mock_company

        # Clear occupant
        tile.occupant = None
        tile_check = map_obj.get_tile(2, 3)
        assert tile_check is not None
        assert tile_check.occupant is None

    def test_calculate_distance_helper(self) -> None:
        """Test calculate_distance() helper function."""
        from vibe_game.map.map import calculate_distance

        # Same position
        assert calculate_distance((0, 0), (0, 0)) == 0.0

        # Adjacent tiles (horizontal)
        assert calculate_distance((0, 0), (1, 0)) == 1.0

        # Adjacent tiles (vertical)
        assert calculate_distance((0, 0), (0, 1)) == 1.0

        # Diagonal
        dist = calculate_distance((0, 0), (3, 4))
        assert dist == 5.0  # 3-4-5 triangle

        # Symmetric
        assert calculate_distance((5, 5), (10, 10)) == calculate_distance((10, 10), (5, 5))
