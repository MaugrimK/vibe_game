"""Main pygame-CE interface controller.

Manages window creation, event loop, rendering coordination, and input handling
for the graphical user interface.
"""

from typing import TYPE_CHECKING

import pygame

from vibe_game.interface.game_interface import GameInterface
from vibe_game.pygame_ui.button import Button
from vibe_game.pygame_ui.button_panel import ButtonPanel
from vibe_game.pygame_ui.camera import Camera
from vibe_game.pygame_ui.company_mover import CompanyMover
from vibe_game.pygame_ui.logs_panel import LogsPanel
from vibe_game.pygame_ui.map_renderer import MapRenderer
from vibe_game.pygame_ui.selection_manager import SelectionManager
from vibe_game.pygame_ui.selection_panel import SelectionPanel
from vibe_game.pygame_ui.sprite_atlas import SpriteAtlas
from vibe_game.pygame_ui.stats_panel import StatsPanel
from vibe_game.pygame_ui.zone_overlay_renderer import ZoneOverlayRenderer
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState


class PygameInterface:
    """Main controller for the pygame-ce interface.

    Manages window creation, event loop, rendering coordination, and input handling.

    Attributes:
        game_state: Reference to game state
        screen: Pygame display surface
        clock: Pygame clock for frame rate control
        camera: Camera for viewport management
        sprite_atlas: Sprite atlas for loading sprites
        map_renderer: Map renderer for rendering
        running: Whether the game loop is running
        tile_size: Size of tiles in pixels
    """

    TARGET_FPS = 30  # FR-003

    def __init__(
        self,
        game_state: "GameState",
        tile_size: int = 32,
        screen_size: str = "small_screen",
    ):
        """Initialize the pygame interface.

        Args:
            game_state: Game state to render
            tile_size: Size of tiles in pixels (default: 32)
            screen_size: "small_screen" or "large_screen" (default: "small_screen")
        """
        # Set dimensions based on screen size
        if screen_size == "large_screen":
            # Large screen: original pre-reduction values
            self.WINDOW_WIDTH = 2200
            self.WINDOW_HEIGHT = 1200
            self.MAP_VIEWPORT_WIDTH = 1200
            self.MAP_VIEWPORT_HEIGHT = 1000
            self.BUTTON_PANEL_WIDTH = 100
            self.BUTTON_PANEL_HEIGHT = 100
            self.SELECTION_PANEL_WIDTH = 1100
            self.SELECTION_PANEL_HEIGHT = 100
            self.STATS_PANEL_WIDTH = 900
            self.STATS_PANEL_HEIGHT = 550
            self.LOGS_PANEL_WIDTH = 900
            self.LOGS_PANEL_HEIGHT = 550
        else:
            # Small screen (default)
            self.WINDOW_WIDTH = 1400
            self.WINDOW_HEIGHT = 820
            self.MAP_VIEWPORT_WIDTH = 800
            self.MAP_VIEWPORT_HEIGHT = 650
            self.BUTTON_PANEL_WIDTH = 100
            self.BUTTON_PANEL_HEIGHT = 100
            self.SELECTION_PANEL_WIDTH = 700
            self.SELECTION_PANEL_HEIGHT = 100
            self.STATS_PANEL_WIDTH = 600
            self.STATS_PANEL_HEIGHT = 450
            self.LOGS_PANEL_WIDTH = 600
            self.LOGS_PANEL_HEIGHT = 350
        self.game_state = game_state
        self.tile_size = tile_size
        self.running = False

        # Create game interface
        self.game_interface = GameInterface(game_state)
        self.last_log_count = 0  # Track log count for incremental updates

        # Initialize pygame
        pygame.init()

        # Create display surface (FR-001, FR-002)
        self.screen = pygame.display.set_mode(
            (self.WINDOW_WIDTH, self.WINDOW_HEIGHT),
        )
        pygame.display.set_caption("Vibe Game")

        # Setup clock for frame rate control (FR-003)
        self.clock = pygame.time.Clock()

        # Initialize camera (constrained to map viewport)
        self.camera = Camera(
            x=0.0,
            y=0.0,
            viewport_width=self.MAP_VIEWPORT_WIDTH,
            viewport_height=self.MAP_VIEWPORT_HEIGHT,
        )

        # Initialize sprite atlas and map renderer
        self.sprite_atlas = SpriteAtlas(tile_size=tile_size)
        self.map_renderer = MapRenderer(self.sprite_atlas, tile_size=tile_size)

        # Initialize font for text rendering
        self.font = pygame.font.Font(None, 36)  # Default pygame font, size 36

        # Initialize zone overlay renderer
        self.zone_overlay_renderer = ZoneOverlayRenderer()

        # Initialize stats panel (top-right)
        stats_panel_x = self.MAP_VIEWPORT_WIDTH
        stats_panel_y = 0
        self.stats_panel = StatsPanel(
            position=(stats_panel_x, stats_panel_y),
            size=(self.STATS_PANEL_WIDTH, self.STATS_PANEL_HEIGHT),
        )

        # Initialize logs panel (bottom-right)
        logs_panel_x = self.MAP_VIEWPORT_WIDTH
        logs_panel_y = self.STATS_PANEL_HEIGHT
        self.logs_panel = LogsPanel(
            position=(logs_panel_x, logs_panel_y),
            size=(self.LOGS_PANEL_WIDTH, self.LOGS_PANEL_HEIGHT),
        )

        # Initialize button panel with two buttons
        self.button_panel = ButtonPanel(
            position=(0, self.MAP_VIEWPORT_HEIGHT),
            size=(self.BUTTON_PANEL_WIDTH, self.BUTTON_PANEL_HEIGHT),
        )

        # Create "End Turn" button at top-left (0, 0) within panel
        end_turn_button = Button(
            position=(0, self.MAP_VIEWPORT_HEIGHT),  # Absolute screen position
            label="End Turn",
            callback=self._on_end_turn_click,
            is_toggle=False,
        )
        self.button_panel.add_button(end_turn_button)

        # Create "Zones" button at top-right (50, 0) within panel
        zones_button = Button(
            position=(50, self.MAP_VIEWPORT_HEIGHT),  # Absolute screen position
            label="Zones",
            callback=self._on_zones_click,
            is_toggle=True,
        )
        self.button_panel.add_button(zones_button)

        # Create "Grid" button at bottom-left (0, 50) within panel
        grid_button = Button(
            position=(0, self.MAP_VIEWPORT_HEIGHT + 50),  # Absolute screen position
            label="Grid",
            callback=self._on_grid_click,
            is_toggle=True,
        )
        self.button_panel.add_button(grid_button)

        # Initialize selection panel (to the right of button panel)
        self.selection_panel = SelectionPanel(
            position=(self.BUTTON_PANEL_WIDTH, self.MAP_VIEWPORT_HEIGHT),
            size=(self.SELECTION_PANEL_WIDTH, self.SELECTION_PANEL_HEIGHT),
            logs_panel=self.logs_panel,
        )

        # Initialize selection manager
        self.selection_manager = SelectionManager(game_state)

        # Initialize company mover
        self.company_mover = CompanyMover(self.game_interface, self.logs_panel)

        # Camera panning speed (tiles per key press)
        self.pan_speed = 1.0

    def run(self) -> None:
        """Run the main game loop.

        Handles events, updates camera, and renders the map at 60 FPS.
        """
        self.running = True

        while self.running:
            # Calculate delta time for button updates
            dt = self.clock.get_time() / 1000.0  # Convert ms to seconds

            # Handle events
            self._handle_events()

            # Handle camera panning (FR-009)
            self._handle_camera_input()

            # Clamp camera to map boundaries (FR-010)
            map_dims = self.game_interface.get_map_dimensions()
            if map_dims is not None:
                width, height = map_dims
                self.camera.clamp_to_bounds(width, height, self.tile_size)

            # Update button panel (for pressed state auto-reset)
            self.button_panel.update(dt)

            # Update selection panel buttons (for pressed state auto-reset)
            self.selection_panel.update_buttons(dt)

            # Render
            self._render()

            # Frame rate control (FR-003)
            self.clock.tick(self.TARGET_FPS)

        # Cleanup
        pygame.quit()

    def _handle_events(self) -> None:
        """Handle pygame events.

        Processes window close events, zoom controls, mouse events, and other system events.
        """
        for event in pygame.event.get():
            # Handle window close (FR-004)
            if event.type == pygame.QUIT:
                self.running = False

            # Handle escape key to exit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                # Handle zoom controls (FR-012)
                if event.key in (pygame.K_PLUS, pygame.K_EQUALS):
                    self.camera.zoom_in()
                if event.key == pygame.K_MINUS:
                    self.camera.zoom_out()

            # Handle mouse wheel for zoom (FR-012)
            if event.type == pygame.MOUSEWHEEL:
                if event.y > 0:
                    self.camera.zoom_in()
                elif event.y < 0:
                    self.camera.zoom_out()

            # Handle mouse motion for button hover states
            if event.type == pygame.MOUSEMOTION:
                self.button_panel.handle_mouse_motion(event.pos)
                self.selection_panel.handle_mouse_motion(event.pos, self.game_interface)

            # Handle mouse clicks
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    self._handle_left_click(event.pos)

    def _handle_left_click(self, mouse_pos: tuple[int, int]) -> None:
        """Handle left mouse click.

        Args:
            mouse_pos: Mouse position (x, y)
        """
        # Check if click is on button panel
        if self.button_panel.handle_mouse_click(mouse_pos, self.game_state):
            return

        # Check if click is on selection panel (for settlement buttons)
        if self.selection_panel.handle_button_click(mouse_pos, self.game_interface):
            return

        # Check if click is on map viewport
        if (
            0 <= mouse_pos[0] < self.MAP_VIEWPORT_WIDTH
            and 0 <= mouse_pos[1] < self.MAP_VIEWPORT_HEIGHT
        ):
            # Handle map click for selection or movement
            self._handle_map_click(mouse_pos)

    def _handle_map_click(self, mouse_pos: tuple[int, int]) -> None:
        """Handle mouse click on map viewport.

        Args:
            mouse_pos: Mouse position (x, y)
        """
        # If a player's company is selected, try to move it
        if (
            self.selection_manager.selected_type == "company"
            and self.selection_manager.selected_entity is not None
            and self.selection_manager.is_player_entity(self.selection_manager.selected_entity)
        ):
            # Convert to grid coordinates using dimetric projection
            map_dims = self.game_interface.get_map_dimensions()
            if map_dims is not None:
                width, height = map_dims
                tile_coords = self.camera.get_tile_at_screen_pos_dimetric(
                    mouse_pos[0],
                    mouse_pos[1],
                    width,
                    height,
                )
                if tile_coords is None:
                    # Click was not inside any diamond, ignore movement
                    return
                grid_x, grid_y = tile_coords
            else:
                return

            # Try to move company (we know it's a Company from the if condition)
            assert isinstance(self.selection_manager.selected_entity, Company)
            self.company_mover.set_selected_company(self.selection_manager.selected_entity)
            if self.company_mover.move_to(grid_x, grid_y):
                # Clear selection after successful move
                self.selection_manager.clear_selection()
                self.selection_panel.update(None)
                return

        # Handle selection change
        selection_changed = self.selection_manager.handle_map_click(
            mouse_pos, self.camera, self.tile_size
        )

        if selection_changed:
            # Update selection panel
            self.selection_panel.update(self.selection_manager.get_selected_entity())

    def _handle_camera_input(self) -> None:
        """Handle keyboard input for camera panning.

        Supports arrow keys and WASD keys for panning (FR-009).
        Controls are rotated 45° to match the isometric view.
        """
        keys = pygame.key.get_pressed()

        # Dimetric mode: rotate controls 45° for natural isometric panning
        # UP = northwest (decrease both x and y)
        # DOWN = southeast (increase both x and y)
        # LEFT = southwest (decrease x, increase y)
        # RIGHT = northeast (increase x, decrease y)

        # Arrow keys
        if keys[pygame.K_UP]:
            self.camera.pan(-self.pan_speed, -self.pan_speed)
        if keys[pygame.K_DOWN]:
            self.camera.pan(self.pan_speed, self.pan_speed)
        if keys[pygame.K_LEFT]:
            self.camera.pan(-self.pan_speed, self.pan_speed)
        if keys[pygame.K_RIGHT]:
            self.camera.pan(self.pan_speed, -self.pan_speed)

        # WASD keys
        if keys[pygame.K_w]:
            self.camera.pan(-self.pan_speed, -self.pan_speed)
        if keys[pygame.K_s]:
            self.camera.pan(self.pan_speed, self.pan_speed)
        if keys[pygame.K_a]:
            self.camera.pan(-self.pan_speed, self.pan_speed)
        if keys[pygame.K_d]:
            self.camera.pan(self.pan_speed, -self.pan_speed)

    def _render(self) -> None:
        """Render the current frame.

        Clears screen, renders map viewport with zone overlays, button panel,
        selection panel, stats panel, and logs panel.
        """
        # Clear entire screen to black
        self.screen.fill((0, 0, 0))

        # Render map to map viewport (top-left)
        map_surface = self.screen.subsurface(
            pygame.Rect(0, 0, self.MAP_VIEWPORT_WIDTH, self.MAP_VIEWPORT_HEIGHT)
        )
        self.map_renderer.render(map_surface, self.camera, self.game_interface)

        # Render zone overlays on map (if enabled)
        self.zone_overlay_renderer.render(map_surface, self.camera, self.game_state)

        # Render button panel (bottom-left)
        self.button_panel.render(self.screen)

        # Render selection panel (to the right of button panel)
        self.selection_panel.render(self.screen, self.game_interface)

        # Render selection highlight on map (if entity selected)
        if self.selection_manager.is_entity_selected():
            self._render_selection_highlight(map_surface, self.camera)

        # Render right panels (stats and logs)
        self._render_right_panels()

        # Render borders around all panels
        self._render_panel_borders()

        # Update display
        pygame.display.flip()

    def _render_right_panels(self) -> None:
        """Render the right-side stats and logs panels."""
        # Get player and opponent faction IDs
        player_faction_id = None
        opponent_faction_id = None

        for faction in self.game_interface.get_all_factions():
            if not faction.is_ai:
                player_faction_id = faction.id
            else:
                opponent_faction_id = faction.id

        # Get faction stats from interface and render stats panel (top-right)
        if player_faction_id and opponent_faction_id:
            player_stats, opponent_stats = self.game_interface.get_dual_faction_stats(
                player_faction_id, opponent_faction_id
            )
            self.stats_panel.render(self.screen, player_stats, opponent_stats)

        # Get new logs from interface
        current_log_count = self.game_interface.get_log_count()
        if current_log_count > self.last_log_count:
            new_logs = self.game_interface.get_new_logs(self.last_log_count)
            for log_entry in new_logs:
                self.logs_panel.add_message(log_entry.message, log_entry.color)
            self.last_log_count = current_log_count

        # Render logs panel (bottom-right)
        self.logs_panel.render(self.screen)

    def _render_selection_highlight(self, map_surface: pygame.Surface, camera: Camera) -> None:
        """Render selection highlight on map.

        Args:
            map_surface: Map viewport surface to render to
            camera: Camera for viewport calculations
        """
        entity = self.selection_manager.get_selected_entity()
        if entity is None:
            return

        # Get entity position
        if isinstance(entity, Company):
            entity_x, entity_y = entity.position
        elif isinstance(entity, Settlement):
            entity_x, entity_y = entity.position
        else:
            return

        # Draw yellow diamond border around selected entity
        highlight_color = (255, 255, 0)  # Yellow
        corners = self.map_renderer.get_tile_corners(entity_x, entity_y, camera)
        pygame.draw.lines(map_surface, highlight_color, closed=True, points=corners, width=3)

    def _render_panel_borders(self) -> None:
        """Render white borders around all panels."""
        border_color = (255, 255, 255)  # White
        border_width = 1

        # Map viewport border (top-left)
        pygame.draw.rect(
            self.screen,
            border_color,
            pygame.Rect(0, 0, self.MAP_VIEWPORT_WIDTH, self.MAP_VIEWPORT_HEIGHT),
            border_width,
        )

        # Button panel border is rendered by the ButtonPanel itself

        # Selection panel border is rendered by the SelectionPanel itself

        # Stats panel border (top-right)
        stats_panel_x = self.MAP_VIEWPORT_WIDTH
        stats_panel_y = 0
        pygame.draw.rect(
            self.screen,
            border_color,
            pygame.Rect(
                stats_panel_x, stats_panel_y, self.STATS_PANEL_WIDTH, self.STATS_PANEL_HEIGHT
            ),
            border_width,
        )

        # Logs panel border (bottom-right)
        logs_panel_x = self.MAP_VIEWPORT_WIDTH
        logs_panel_y = self.STATS_PANEL_HEIGHT
        pygame.draw.rect(
            self.screen,
            border_color,
            pygame.Rect(logs_panel_x, logs_panel_y, self.LOGS_PANEL_WIDTH, self.LOGS_PANEL_HEIGHT),
            border_width,
        )

    def get_fps(self) -> float:
        """Get current frame rate.

        Returns:
            Current FPS as measured by pygame clock
        """
        return float(self.clock.get_fps())

    def _on_end_turn_click(self) -> None:
        """Handle End Turn button click.

        Advances the game turn counter by 1 and processes all game systems
        (economy, AI, combat, etc.).
        """
        # End turn via game interface
        # Log messages are handled automatically via the game interface's action log
        result = self.game_interface.end_turn()

        # Only print to console for debugging
        if result.success:
            print(result.message)
        else:
            print(f"Error: {result.message}")

    def _on_zones_click(self) -> None:
        """Handle Zones button click.

        Toggles zone overlay visibility on the map.
        """
        self.zone_overlay_renderer.toggle_visibility()
        print(f"Zones {'enabled' if self.zone_overlay_renderer.is_visible() else 'disabled'}")

    def _on_grid_click(self) -> None:
        """Handle Grid button click.

        Toggles grid border visibility on the map.
        """
        self.map_renderer.toggle_grid()
        print(f"Grid {'enabled' if self.map_renderer.is_grid_visible() else 'disabled'}")
