"""Selection panel component for pygame-CE UI.

Displays information about selected entities using specialized renderers.
Positioned at (100, 1000) with size 1100x100 (to the right of button panel).
"""

from typing import TYPE_CHECKING

import pygame

from vibe_game.pygame_ui.company_selection_renderer import CompanySelectionRenderer
from vibe_game.pygame_ui.settlement_selection_renderer import SettlementSelectionRenderer
from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company

if TYPE_CHECKING:
    from vibe_game.interface.game_interface import GameInterface
    from vibe_game.pygame_ui.logs_panel import LogsPanel


class SelectionPanel:
    """Displays information about selected entities.

    Uses specialized renderers for companies and settlements.

    Attributes:
        position: (x, y) position of panel
        size: (width, height) size of panel
        background_color: Panel background color
        border_color: Panel border color
        selected_entity: Currently selected entity
        company_renderer: Renderer for company information
        settlement_renderer: Renderer for settlement information
        logs_panel: Logs panel for error messages
    """

    BACKGROUND_COLOR = (40, 40, 40)  # Dark gray
    BORDER_COLOR = (255, 255, 255)  # White
    TEXT_COLOR = (255, 255, 255)  # White

    def __init__(
        self,
        position: tuple[int, int],
        size: tuple[int, int],
        logs_panel: "LogsPanel",
    ):
        """Initialize selection panel.

        Args:
            position: (x, y) position of panel
            size: (width, height) size of panel
            logs_panel: Logs panel for error messages
        """
        self.position = position
        self.size = size
        self.background_color = self.BACKGROUND_COLOR
        self.border_color = self.BORDER_COLOR
        self.selected_entity: Company | Settlement | None = None
        self.logs_panel = logs_panel

        # Initialize renderers
        self.company_renderer = CompanySelectionRenderer(position, size)
        self.settlement_renderer = SettlementSelectionRenderer(position, size, logs_panel)

        # Initialize font for text rendering
        self.font = pygame.font.Font(None, 24)  # Medium font size

    def render(self, screen: pygame.Surface, game_interface: "GameInterface") -> None:
        """Render selection panel with entity information.

        Args:
            screen: Pygame surface to render to
            game_interface: Game interface for commands
        """
        # Draw panel background
        panel_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, self.background_color, panel_rect)

        # Draw panel border
        pygame.draw.rect(screen, self.border_color, panel_rect, 1)

        # Render entity information if something is selected
        if self.selected_entity is not None:
            if isinstance(self.selected_entity, Company):
                self.company_renderer.render(screen, self.selected_entity)
            elif isinstance(self.selected_entity, Settlement):
                self.settlement_renderer.render(screen, self.selected_entity, game_interface)
        else:
            # Render placeholder text "No selection" centered
            text_surface = self.font.render("No selection", True, self.TEXT_COLOR)
            text_rect = text_surface.get_rect(
                center=(
                    self.position[0] + self.size[0] // 2,
                    self.position[1] + self.size[1] // 2,
                )
            )
            screen.blit(text_surface, text_rect)

    def update(self, entity: Company | Settlement | None) -> None:
        """Update selected entity.

        Args:
            entity: Entity to display information for
        """
        self.selected_entity = entity

    def handle_button_click(
        self,
        mouse_pos: tuple[int, int],
        game_interface: "GameInterface",
    ) -> bool:
        """Handle button clicks within selection panel.

        Args:
            mouse_pos: Mouse position (x, y)
            game_interface: Game interface for commands

        Returns:
            True if a button was clicked, False otherwise
        """
        # Only handle clicks if a settlement is selected
        if isinstance(self.selected_entity, Settlement):
            return self.settlement_renderer.handle_button_click(
                mouse_pos, self.selected_entity, game_interface
            )
        return False

    def handle_mouse_motion(
        self, mouse_pos: tuple[int, int], game_interface: "GameInterface"
    ) -> None:
        """Handle mouse motion for button hover states.

        Args:
            mouse_pos: Mouse position (x, y)
            game_interface: Game interface for commands
        """
        # Only handle hover if a settlement is selected
        if isinstance(self.selected_entity, Settlement):
            self.settlement_renderer.handle_mouse_motion(
                mouse_pos, self.selected_entity, game_interface
            )

    def update_buttons(self, dt: float) -> None:
        """Update button states (for pressed state auto-reset).

        Args:
            dt: Time elapsed since last frame in seconds
        """
        # Update settlement renderer buttons
        self.settlement_renderer.update(dt)
