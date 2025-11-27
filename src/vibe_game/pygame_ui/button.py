"""Button component for pygame-CE UI.

Individual clickable buttons with visual states (normal, hover, pressed, active)
and text labels. Supports toggle buttons with callback functions.
"""

from collections.abc import Callable

import pygame


class Button:
    """Individual clickable button with visual states and text label.

    Attributes:
        position: (x, y) position of button in pixels
        size: (width, height) size of button in pixels (default: 50x50)
        label: Text label to display on button
        state: Current visual state (normal, hover, pressed)
        is_toggle: Whether this is a toggle button
        is_active: Whether toggle button is currently active/on
        callback: Function to call when button is clicked
        font_size: Font size for button label
    """

    # Visual state colors
    COLOR_NORMAL = (128, 128, 128)  # Gray
    COLOR_HOVER = (160, 160, 160)  # Light gray
    COLOR_PRESSED = (96, 96, 96)  # Dark gray
    COLOR_ACTIVE = (100, 120, 160)  # Blue-gray for toggle active state
    COLOR_BORDER = (200, 200, 200)  # Light gray border
    COLOR_TEXT = (255, 255, 255)  # White text

    def __init__(
        self,
        position: tuple[int, int],
        label: str,
        callback: Callable[[], None] | None = None,
        is_toggle: bool = False,
        size: tuple[int, int] = (50, 50),
        font_size: int = 12,
    ):
        """Initialize button.

        Args:
            position: (x, y) position of button
            label: Text label for button
            callback: Function to call when clicked (optional)
            is_toggle: Whether this is a toggle button (default: False)
            size: (width, height) of button (default: 50x50)
            font_size: Font size for label (default: 12)
        """
        self.position = position
        self.size = size
        self.label = label
        self.state = "normal"
        self.is_toggle = is_toggle
        self.is_active = False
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
        if self.is_toggle and self.is_active:
            bg_color = self.COLOR_ACTIVE
        elif self.state == "pressed":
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

        # Render label (split by spaces for multi-line)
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

    def on_click(self) -> None:
        """Handle button click.

        Shows pressed state briefly, toggles if toggle button,
        and calls callback if provided.
        """
        # Show pressed state
        self.state = "pressed"

        # Toggle active state if this is a toggle button
        if self.is_toggle:
            self.is_active = not self.is_active

        # Call callback if provided
        if self.callback:
            self.callback()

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
