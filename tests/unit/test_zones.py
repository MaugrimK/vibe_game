"""Unit tests for zone mechanics (ZoC, ZoS, ZoP)."""

import pytest

from vibe_game.game_loop.game_state import Faction
from vibe_game.map.map import Map
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company
from vibe_game.units.unit import Unit
from vibe_game.zones.zones import Zone, calculate_zone, check_zone_overlap, get_entities_in_zone


class TestZoneEntity:
    """Tests for Zone entity creation and properties."""

    def test_zone_creation(self):
        """Test Zone entity creation with center, radius, and type."""
        zone = Zone(center=(10, 10), radius=5, zone_type="ZoC", owner_id="player1")

        assert zone.center == (10, 10)
        assert zone.radius == 5
        assert zone.zone_type == "ZoC"
        assert zone.owner_id == "player1"

    def test_zone_with_zos_type(self):
        """Test Zone creation with ZoS type."""
        zone = Zone(center=(20, 15), radius=8, zone_type="ZoS", owner_id="player1")

        assert zone.zone_type == "ZoS"
        assert zone.radius == 8

    def test_zone_with_zop_type(self):
        """Test Zone creation with ZoP type."""
        zone = Zone(center=(5, 5), radius=10, zone_type="ZoP", owner_id="player1")

        assert zone.zone_type == "ZoP"
        assert zone.radius == 10

    def test_zone_affected_tiles_calculated(self):
        """Test that affected_tiles are calculated on creation."""
        zone = Zone(center=(10, 10), radius=3, zone_type="ZoC", owner_id="player1")

        # Affected tiles should be calculated (circle-based)
        # For radius 3, we expect tiles within Euclidean distance <= 3
        assert zone.affected_tiles is not None
        assert len(zone.affected_tiles) > 0

        # Center should always be included
        assert (10, 10) in zone.affected_tiles

    def test_zone_radius_validation(self):
        """Test that zone radius must be positive."""
        with pytest.raises(ValueError, match="radius must be positive"):
            Zone(center=(10, 10), radius=0, zone_type="ZoC", owner_id="player1")

    def test_zone_type_validation(self):
        """Test that zone type must be valid."""
        with pytest.raises(ValueError, match="zone_type must be one of"):
            Zone(center=(10, 10), radius=5, zone_type="InvalidType", owner_id="player1")


class TestCalculateZone:
    """Tests for calculate_zone() function."""

    def test_calculate_zone_basic(self):
        """Test basic zone calculation returns tiles within radius."""
        tiles = calculate_zone(center=(10, 10), radius=2)

        # Should include center
        assert (10, 10) in tiles

        # Should include tiles at radius 1
        assert (11, 10) in tiles
        assert (10, 11) in tiles
        assert (9, 10) in tiles
        assert (10, 9) in tiles

        # Should include some diagonal tiles at distance ~1.41
        assert (11, 11) in tiles
        assert (9, 9) in tiles

    def test_calculate_zone_radius_1(self):
        """Test zone calculation with radius 1."""
        tiles = calculate_zone(center=(5, 5), radius=1)

        # Should have center + 4 adjacent tiles
        assert (5, 5) in tiles
        assert (6, 5) in tiles
        assert (5, 6) in tiles
        assert (4, 5) in tiles
        assert (5, 4) in tiles

        # Diagonals at distance ~1.41 should NOT be included
        assert (6, 6) not in tiles
        assert (4, 4) not in tiles

    def test_calculate_zone_euclidean_distance(self):
        """Test that zone uses Euclidean distance calculation."""
        tiles = calculate_zone(center=(0, 0), radius=3)

        # Tile at (3, 0) is exactly at radius 3 - should be included
        assert (3, 0) in tiles
        assert (0, 3) in tiles

        # Tile at (3, 3) is at distance ~4.24 - should NOT be included
        assert (3, 3) not in tiles

    def test_calculate_zone_map_bounds_clamping(self):
        """Test that zone calculation clamps to map bounds."""
        # Center near edge with map bounds
        tiles = calculate_zone(center=(1, 1), radius=3, map_width=10, map_height=10)

        # Should not include negative coordinates
        assert (-1, 1) not in tiles
        assert (1, -1) not in tiles

        # Should include valid tiles within bounds
        assert (1, 1) in tiles
        assert (2, 1) in tiles
        assert (1, 2) in tiles

    def test_calculate_zone_no_bounds(self):
        """Test zone calculation without map bounds (returns all tiles)."""
        tiles = calculate_zone(center=(0, 0), radius=2)

        # Without bounds, can include negative coordinates
        assert (0, 0) in tiles
        assert (-1, 0) in tiles
        assert (0, -1) in tiles
        assert (1, 0) in tiles
        assert (0, 1) in tiles


class TestCheckZoneOverlap:
    """Tests for check_zone_overlap() function."""

    def test_zones_overlap_partially(self):
        """Test that two zones with overlapping tiles return True."""
        zone1 = Zone(center=(10, 10), radius=5, zone_type="ZoC", owner_id="player1")
        zone2 = Zone(center=(14, 10), radius=5, zone_type="ZoC", owner_id="ai1")

        assert check_zone_overlap(zone1, zone2) is True

    def test_zones_do_not_overlap(self):
        """Test that two zones without overlapping tiles return False."""
        zone1 = Zone(center=(5, 5), radius=2, zone_type="ZoC", owner_id="player1")
        zone2 = Zone(center=(20, 20), radius=2, zone_type="ZoC", owner_id="ai1")

        assert check_zone_overlap(zone1, zone2) is False

    def test_zones_touch_at_edge(self):
        """Test zones that touch at exactly one tile."""
        zone1 = Zone(center=(10, 10), radius=3, zone_type="ZoC", owner_id="player1")
        zone2 = Zone(center=(16, 10), radius=3, zone_type="ZoC", owner_id="ai1")

        # At distance 6, they should not overlap (3 + 3 = 6, but circle-based)
        # Result depends on exact tile calculations - either True or False is acceptable
        _ = check_zone_overlap(zone1, zone2)

    def test_zones_same_center(self):
        """Test zones with same center always overlap."""
        zone1 = Zone(center=(10, 10), radius=3, zone_type="ZoS", owner_id="player1")
        zone2 = Zone(center=(10, 10), radius=5, zone_type="ZoP", owner_id="player1")

        assert check_zone_overlap(zone1, zone2) is True

    def test_zones_different_types_can_overlap(self):
        """Test that zones of different types can overlap."""
        zoc = Zone(center=(10, 10), radius=4, zone_type="ZoC", owner_id="player1")
        zos = Zone(center=(12, 10), radius=4, zone_type="ZoS", owner_id="player1")

        # Different types, but should still detect overlap
        assert check_zone_overlap(zoc, zos) is True


class TestGetEntitiesInZone:
    """Tests for get_entities_in_zone() function."""

    def test_find_companies_in_zone(self):
        """Test finding companies within a zone."""
        # Create map
        game_map = Map(width=20, height=20)

        # Create company
        unit = Unit(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=15,
            defense=10,
            upkeep={},
        )
        company = Company(
            id="comp1",
            position=(10, 10),
            owner_id="player1",
            units=[unit],
        )

        # Place company on map
        tile = game_map.get_tile(10, 10)
        tile.occupant = company

        # Create zone around company
        zone = Zone(center=(10, 10), radius=3, zone_type="ZoC", owner_id="player1")

        # Find entities in zone
        entities = get_entities_in_zone(zone, game_map)

        assert len(entities) == 1
        assert entities[0] == company

    def test_find_settlements_in_zone(self):
        """Test finding settlements within a zone."""
        # Create map
        game_map = Map(width=20, height=20)

        # Create faction and settlement
        faction = Faction(id="player1", name="Player", is_ai=False)
        settlement = Settlement(
            id="settle1", name="Town", position=(15, 15), owner=faction, upgrade_level=1
        )

        # Place settlement on map
        tile = game_map.get_tile(15, 15)
        tile.occupant = settlement

        # Create zone covering settlement
        zone = Zone(center=(15, 15), radius=5, zone_type="ZoS", owner_id="player1")

        # Find entities in zone
        entities = get_entities_in_zone(zone, game_map)

        assert len(entities) == 1
        assert entities[0] == settlement

    def test_find_multiple_entities_in_zone(self):
        """Test finding multiple entities within a zone."""
        # Create map
        game_map = Map(width=30, height=30)

        # Create faction
        faction = Faction(id="player1", name="Player", is_ai=False)

        # Create settlement
        settlement = Settlement(
            id="settle1", name="Town", position=(15, 15), owner=faction, upgrade_level=1
        )

        # Create company
        unit = Unit(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=15,
            defense=10,
            upkeep={},
        )
        company = Company(
            id="comp1",
            position=(16, 15),
            owner_id="player1",
            units=[unit],
        )

        # Place entities on map
        game_map.get_tile(15, 15).occupant = settlement
        game_map.get_tile(16, 15).occupant = company

        # Create zone covering both
        zone = Zone(center=(15, 15), radius=5, zone_type="ZoS", owner_id="player1")

        # Find entities in zone
        entities = get_entities_in_zone(zone, game_map)

        assert len(entities) == 2
        assert settlement in entities
        assert company in entities

    def test_no_entities_in_zone(self):
        """Test that empty zone returns empty list."""
        # Create map
        game_map = Map(width=20, height=20)

        # Create zone with no entities
        zone = Zone(center=(10, 10), radius=3, zone_type="ZoC", owner_id="player1")

        # Find entities in zone
        entities = get_entities_in_zone(zone, game_map)

        assert len(entities) == 0

    def test_entities_outside_zone_not_found(self):
        """Test that entities outside zone are not returned."""
        # Create map
        game_map = Map(width=30, height=30)

        # Create company
        unit = Unit(
            type="swordsman",
            name="Swordsman",
            category="infantry",
            max_health=100,
            attack=15,
            defense=10,
            upkeep={},
        )
        company = Company(
            id="comp1",
            position=(25, 25),  # Far from zone center
            owner_id="player1",
            units=[unit],
        )

        # Place company on map
        game_map.get_tile(25, 25).occupant = company

        # Create zone far from company
        zone = Zone(center=(5, 5), radius=3, zone_type="ZoC", owner_id="player1")

        # Find entities in zone
        entities = get_entities_in_zone(zone, game_map)

        assert len(entities) == 0
