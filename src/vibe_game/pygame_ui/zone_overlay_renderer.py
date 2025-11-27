"""Zone overlay renderer for pygame-CE UI.

Renders zone overlays on the map when zones are toggled on.
Shows influence/control zones for settlements (ZoS, ZoP) and companies (ZoC)
by painting individual tiles within zone radius.
"""

from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState
    from vibe_game.pygame_ui.camera import Camera


class ZoneOverlayRenderer:
    """Renders zone overlays on the map.

    Paints individual tiles within zone radius with semi-transparent colors.
    Supports ZoC (Zone of Control), ZoS (Zone of Supply), and ZoP (Zone of Population).
    Priority: ZoC > ZoS > ZoP when zones overlap.

    Attributes:
        visible: Whether zone overlays are currently visible
        zone_alpha: Alpha/opacity value for zone overlays (0-255)
    """

    # Zone colors (RGBA with alpha)
    COLOR_ZOC_PLAYER = (0, 100, 255, 80)  # Blue for player ZoC
    COLOR_ZOC_OPPONENT = (255, 50, 50, 80)  # Red for opponent ZoC
    COLOR_ZOS_PLAYER = (0, 200, 100, 60)  # Green for player ZoS
    COLOR_ZOS_OPPONENT = (255, 150, 0, 60)  # Orange for opponent ZoS
    COLOR_ZOP_PLAYER = (150, 150, 255, 40)  # Light blue for player ZoP
    COLOR_ZOP_OPPONENT = (255, 200, 200, 40)  # Light red for opponent ZoP

    def __init__(self) -> None:
        """Initialize zone overlay renderer."""
        self.visible = False

    def toggle_visibility(self) -> None:
        """Toggle zone overlay visibility on/off."""
        self.visible = not self.visible

    def is_visible(self) -> bool:
        """Check if zone overlays are currently visible.

        Returns:
            True if visible, False otherwise
        """
        return self.visible

    def render(
        self,
        screen: pygame.Surface,
        camera: "Camera",
        game_state: "GameState",
    ) -> None:
        """Render zone overlays on the map using dimetric projection.

        Paints individual tiles within zone radius with semi-transparent colors.
        Renders ZoC (companies), ZoS (settlements), and ZoP (settlements).
        Priority: ZoC > ZoS > ZoP when zones overlap.

        Args:
            screen: Pygame surface to render to (map viewport)
            camera: Camera for coordinate transformations
            game_state: Game state containing factions and settlements
        """
        if not self.visible:
            return

        from vibe_game.zones.zones import calculate_zone

        # Build zone map with priority (ZoC > ZoS > ZoP)
        zone_map: dict[tuple[int, int], tuple[str, bool]] = {}  # {(x, y): (zone_type, is_player)}

        if game_state.map is None:
            return

        # First pass: ZoP (lowest priority)
        for faction in game_state.factions:
            is_player = not faction.is_ai
            for settlement in faction.settlements:
                zop_radius = settlement.zone_of_population_radius
                if zop_radius > 0:
                    zop_tiles = calculate_zone(
                        center=settlement.position,
                        radius=zop_radius,
                        map_width=game_state.map.width,
                        map_height=game_state.map.height,
                    )
                    for tile_pos in zop_tiles:
                        if tile_pos != settlement.position and tile_pos not in zone_map:
                            zone_map[tile_pos] = ("ZoP", is_player)

        # Second pass: ZoS (medium priority)
        for faction in game_state.factions:
            is_player = not faction.is_ai
            for settlement in faction.settlements:
                zos_radius = settlement.zone_of_supply_radius
                if zos_radius > 0:
                    zos_tiles = calculate_zone(
                        center=settlement.position,
                        radius=zos_radius,
                        map_width=game_state.map.width,
                        map_height=game_state.map.height,
                    )
                    for tile_pos in zos_tiles:
                        if tile_pos != settlement.position:
                            # Overwrite ZoP but not ZoC
                            existing = zone_map.get(tile_pos)
                            if existing is None or existing[0] == "ZoP":
                                zone_map[tile_pos] = ("ZoS", is_player)

        # Third pass: ZoC (highest priority)
        for faction in game_state.factions:
            is_player = not faction.is_ai
            for company in faction.companies:
                zoc_radius = company.zone_of_control_radius
                if zoc_radius > 0:
                    zoc_tiles = calculate_zone(
                        center=company.position,
                        radius=zoc_radius,
                        map_width=game_state.map.width,
                        map_height=game_state.map.height,
                    )
                    for tile_pos in zoc_tiles:
                        if tile_pos != company.position:
                            # Always overwrite (highest priority)
                            zone_map[tile_pos] = ("ZoC", is_player)

        # Create a transparent surface for zone overlays
        zone_surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        # Render each zone tile
        for (tile_x, tile_y), (zone_type, is_player) in zone_map.items():
            # Determine color based on zone type and faction
            if zone_type == "ZoC":
                color = self.COLOR_ZOC_PLAYER if is_player else self.COLOR_ZOC_OPPONENT
            elif zone_type == "ZoS":
                color = self.COLOR_ZOS_PLAYER if is_player else self.COLOR_ZOS_OPPONENT
            else:  # ZoP
                color = self.COLOR_ZOP_PLAYER if is_player else self.COLOR_ZOP_OPPONENT

            # Get diamond corners for this tile
            center_x, center_y = camera.world_to_screen_dimetric(tile_x, tile_y)
            half_width = camera.TILE_WIDTH / 2 * camera.zoom
            half_height = camera.TILE_HEIGHT / 2 * camera.zoom

            # Diamond corners (top, right, bottom, left)
            corners = [
                (center_x, center_y - half_height),  # Top
                (center_x + half_width, center_y),  # Right
                (center_x, center_y + half_height),  # Bottom
                (center_x - half_width, center_y),  # Left
            ]

            # Calculate bounding box for visibility check
            min_x = min(c[0] for c in corners)
            max_x = max(c[0] for c in corners)
            min_y = min(c[1] for c in corners)
            max_y = max(c[1] for c in corners)

            viewport_width, viewport_height = screen.get_size()
            if max_x >= 0 and min_x < viewport_width and max_y >= 0 and min_y < viewport_height:
                # Draw semi-transparent diamond for this tile
                pygame.draw.polygon(zone_surface, color, corners)

        # Blit zone surface onto screen
        screen.blit(zone_surface, (0, 0))
