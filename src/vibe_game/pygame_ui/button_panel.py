"""Button panel component for pygame-CE UI.

Container for interactive buttons. Manages button positioning, rendering,
and event handling for the button panel (100x100 at bottom-left).
"""

from typing import TYPE_CHECKING

import pygame

from vibe_game.pygame_ui.button import Button

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState


class ButtonPanel:
    """Container for interactive buttons.

    Manages button positioning, rendering, and event handling.
    Positioned at (0, 1000) with size 100x100.

    Attributes:
        position: (x, y) position of panel
        size: (width, height) size of panel
        buttons: List of buttons in panel
        background_color: Panel background color
        border_color: Panel border color
        zones_enabled: Whether zone overlays are currently visible
    """

    BACKGROUND_COLOR = (40, 40, 40)  # Dark gray
    BORDER_COLOR = (255, 255, 255)  # White

    def __init__(self, position: tuple[int, int] = (0, 1000), size: tuple[int, int] = (100, 100)):
        """Initialize button panel.

        Args:
            position: (x, y) position of panel (default: 0, 1000)
            size: (width, height) size of panel (default: 100x100)
        """
        self.position = position
        self.size = size
        self.buttons: list[Button] = []
        self.background_color = self.BACKGROUND_COLOR
        self.border_color = self.BORDER_COLOR
        self.zones_enabled = False

    def add_button(self, button: Button) -> None:
        """Add button to panel.

        Args:
            button: Button to add
        """
        self.buttons.append(button)

    def toggle_zones(self) -> None:
        """Toggle zone overlay visibility."""
        self.zones_enabled = not self.zones_enabled

    def render(self, screen: pygame.Surface) -> None:
        """Render button panel and all buttons.

        Args:
            screen: Pygame surface to render to
        """
        # Draw panel background
        panel_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, self.background_color, panel_rect)

        # Draw panel border
        pygame.draw.rect(screen, self.border_color, panel_rect, 1)

        # Render all buttons
        for button in self.buttons:
            button.render(screen)

    def handle_mouse_motion(self, pos: tuple[int, int]) -> None:
        """Handle mouse motion events for button hover states.

        Args:
            pos: (x, y) position of mouse cursor
        """
        for button in self.buttons:
            if button.is_hovered(pos):
                button.set_state("hover")
            else:
                # Only reset to normal if not pressed
                if button.state != "pressed":
                    button.set_state("normal")

    def handle_mouse_click(self, pos: tuple[int, int], game_state: "GameState") -> bool:
        """Handle mouse click events for button presses.

        Args:
            pos: (x, y) position of mouse click
            game_state: Game state to pass to button callbacks

        Returns:
            True if a button was clicked, False otherwise
        """
        for button in self.buttons:
            if button.is_hovered(pos):
                button.on_click()
                return True
        return False

    def update(self, dt: float) -> None:
        """Update all buttons (for pressed state auto-reset).

        Args:
            dt: Time elapsed since last frame in seconds
        """
        for button in self.buttons:
            button.update(dt)
