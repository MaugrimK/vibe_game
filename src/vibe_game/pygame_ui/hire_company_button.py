"""Hire company buttons for settlement selection.

Provides clickable buttons for hiring companies at settlements.
Uses the same style as Button class from building_button.py.
"""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import pygame
import yaml

if TYPE_CHECKING:
    from vibe_game.interface.game_interface import GameInterface
    from vibe_game.settlements.settlement import Settlement


class HireCompanyButton:
    """Clickable button for hiring companies.

    Uses same size (50x50) and style as BuildingButton and UpgradeButton.

    Attributes:
        position: (x, y) position of button
        size: (width, height) size of button (default: 50x50)
        label: Text label for button (default: "Hire Company")
        state: Current visual state (normal, hover, pressed)
        callback: Function to call when clicked
        font_size: Font size for label
    """

    # Visual state colors (matching Button from building_button.py)
    COLOR_NORMAL = (128, 128, 128)  # Gray
    COLOR_HOVER = (160, 160, 160)  # Light gray
    COLOR_PRESSED = (96, 96, 96)  # Dark gray
    COLOR_BORDER = (200, 200, 200)  # Light border
    COLOR_TEXT = (255, 255, 255)  # White text

    def __init__(
        self,
        position: tuple[int, int],
        callback: Callable[["Settlement", "GameInterface"], None] | None = None,
        label: str = "Hire Company",
        size: tuple[int, int] = (50, 50),
        font_size: int = 12,
    ):
        """Initialize hire company button.

        Args:
            position: (x, y) position of button
            callback: Function to call when clicked
            label: Text label for button (default: "Hire Company")
            size: (width, height) of button (default: 50x50)
            font_size: Font size for label (default: 12)
        """
        self.position = position
        self.size = size
        self.label = label
        self.state = "normal"
        self.callback = callback
        self.font_size = font_size

        # Initialize font
        self.font = pygame.font.Font(None, font_size)

        # Track pressed state timing for visual feedback
        self.pressed_time = 0.0

    def render(self, screen: pygame.Surface) -> None:
        """Render button to screen.

        Args:
            screen: Pygame surface to render to
        """
        # Determine background color based on state
        if self.state == "pressed":
            bg_color = self.COLOR_PRESSED
        elif self.state == "hover":
            bg_color = self.COLOR_HOVER
        else:
            bg_color = self.COLOR_NORMAL

        # Draw button background
        button_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, bg_color, button_rect)

        # Draw button border
        pygame.draw.rect(screen, self.COLOR_BORDER, button_rect, 1)

        # Render label (multi-line centered)
        self.render_label(screen)

    def render_label(self, screen: pygame.Surface) -> None:
        """Render button label as centered multi-line text.

        Args:
            screen: Pygame surface to render to
        """
        # Split label by spaces for multi-line display
        words = self.label.split()

        # Calculate total height needed for all lines
        line_height = self.font.get_height()
        total_height = line_height * len(words)

        # Starting Y position (centered vertically)
        start_y = self.position[1] + (self.size[1] - total_height) // 2

        # Render each word on its own line
        for i, word in enumerate(words):
            text_surface = self.font.render(word, True, self.COLOR_TEXT)
            text_rect = text_surface.get_rect(
                centerx=self.position[0] + self.size[0] // 2,
                top=start_y + i * line_height,
            )
            screen.blit(text_surface, text_rect)

    def is_hovered(self, mouse_pos: tuple[int, int]) -> bool:
        """Check if mouse is hovering over button.

        Args:
            mouse_pos: (x, y) position of mouse cursor

        Returns:
            True if mouse is over button, False otherwise
        """
        button_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        return bool(button_rect.collidepoint(mouse_pos))

    def set_state(self, state: str) -> None:
        """Set button visual state.

        Args:
            state: One of "normal", "hover", "pressed"
        """
        if state in ("normal", "hover", "pressed"):
            self.state = state

    def on_click(self, settlement: "Settlement", game_interface: "GameInterface") -> None:
        """Handle button click.

        Args:
            settlement: Settlement to hire company from
            game_interface: Game interface for commands
        """
        # Show pressed state
        self.state = "pressed"

        # Call callback if provided
        if self.callback:
            self.callback(settlement, game_interface)

    def update(self, dt: float) -> None:
        """Update button state based on time.

        Auto-resets pressed state after 150ms for visual feedback.

        Args:
            dt: Time elapsed since last frame in seconds
        """
        # Auto-reset pressed state after brief delay (150ms)
        if self.state == "pressed":
            self.pressed_time += dt
            if self.pressed_time >= 0.15:  # 150ms
                self.state = "normal"
                self.pressed_time = 0.0


class CompanyTemplateButton:
    """Clickable button for selecting company template.

    Uses same size (50x50) and style as other buttons.

    Attributes:
        position: (x, y) position of button
        size: (width, height) size of button (default: 50x50)
        template_name: Name of company template
        composition: Dict with front_line, support unit types
        cost: Recruitment cost in gold
        label: Text label for button (template name)
        state: Current visual state (normal, hover, pressed)
        callback: Function to call when clicked
        font_size: Font size for label
    """

    # Visual state colors (matching Button from building_button.py)
    COLOR_NORMAL = (128, 128, 128)  # Gray
    COLOR_HOVER = (160, 160, 160)  # Light gray
    COLOR_PRESSED = (96, 96, 96)  # Dark gray
    COLOR_BORDER = (200, 200, 200)  # Light border
    COLOR_TEXT = (255, 255, 255)  # White text

    def __init__(
        self,
        position: tuple[int, int],
        template_name: str,
        composition: dict[str, list[str]],
        cost: int,
        callback: Callable[["Settlement", "GameInterface"], None] | None = None,
        size: tuple[int, int] = (50, 50),
        font_size: int = 12,
    ):
        """Initialize company template button.

        Args:
            position: (x, y) position of button
            template_name: Name of company template
            composition: Dict with front_line, support unit types
            cost: Recruitment cost in gold
            callback: Function to call when clicked
            size: (width, height) of button (default: 50x50)
            font_size: Font size for label (default: 12)
        """
        self.position = position
        self.size = size
        self.template_name = template_name
        self.composition = composition
        self.cost = cost
        self.label = template_name
        self.state = "normal"
        self.callback = callback
        self.font_size = font_size

        # Initialize font
        self.font = pygame.font.Font(None, font_size)

        # Track pressed state timing for visual feedback
        self.pressed_time = 0.0

    def render(self, screen: pygame.Surface) -> None:
        """Render button to screen.

        Args:
            screen: Pygame surface to render to
        """
        # Determine background color based on state
        if self.state == "pressed":
            bg_color = self.COLOR_PRESSED
        elif self.state == "hover":
            bg_color = self.COLOR_HOVER
        else:
            bg_color = self.COLOR_NORMAL

        # Draw button background
        button_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, bg_color, button_rect)

        # Draw button border
        pygame.draw.rect(screen, self.COLOR_BORDER, button_rect, 1)

        # Render label (multi-line centered)
        self.render_label(screen)

    def render_label(self, screen: pygame.Surface) -> None:
        """Render button label as centered multi-line text.

        Args:
            screen: Pygame surface to render to
        """
        # Split label by spaces for multi-line display
        words = self.label.split()

        # Calculate total height needed for all lines
        line_height = self.font.get_height()
        total_height = line_height * len(words)

        # Starting Y position (centered vertically)
        start_y = self.position[1] + (self.size[1] - total_height) // 2

        # Render each word on its own line
        for i, word in enumerate(words):
            text_surface = self.font.render(word, True, self.COLOR_TEXT)
            text_rect = text_surface.get_rect(
                centerx=self.position[0] + self.size[0] // 2,
                top=start_y + i * line_height,
            )
            screen.blit(text_surface, text_rect)

    def is_hovered(self, mouse_pos: tuple[int, int]) -> bool:
        """Check if mouse is hovering over button.

        Args:
            mouse_pos: (x, y) position of mouse cursor

        Returns:
            True if mouse is over button, False otherwise
        """
        button_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        return bool(button_rect.collidepoint(mouse_pos))

    def set_state(self, state: str) -> None:
        """Set button visual state.

        Args:
            state: One of "normal", "hover", "pressed"
        """
        if state in ("normal", "hover", "pressed"):
            self.state = state

    def on_click(self, settlement: "Settlement", game_interface: "GameInterface") -> None:
        """Handle button click.

        Args:
            settlement: Settlement to hire company from
            game_interface: Game interface for commands
        """
        # Show pressed state
        self.state = "pressed"

        # Call callback if provided
        if self.callback:
            self.callback(settlement, game_interface)

    def update(self, dt: float) -> None:
        """Update button state based on time.

        Auto-resets pressed state after 150ms for visual feedback.

        Args:
            dt: Time elapsed since last frame in seconds
        """
        # Auto-reset pressed state after brief delay (150ms)
        if self.state == "pressed":
            self.pressed_time += dt
            if self.pressed_time >= 0.15:  # 150ms
                self.state = "normal"
                self.pressed_time = 0.0


def load_company_templates() -> list[dict[str, object]]:
    """Load company templates from data/company_templates.yaml.

    Returns:
        List of template dictionaries with keys: name, composition, cost
    """
    # Get project root (go up from src/vibe_game/pygame_ui/)
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    templates_file = project_root / "data" / "company_templates.yaml"

    if not templates_file.exists():
        return []

    with templates_file.open("r") as f:
        templates: list[dict[str, object]] | None = yaml.safe_load(f)

    return templates if templates else []
