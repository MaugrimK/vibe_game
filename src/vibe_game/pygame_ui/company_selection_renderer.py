"""Company selection renderer for pygame UI.

Renders company information in selection panel using compact horizontal layout.
"""

import pygame

from vibe_game.units.company import Company
from vibe_game.units.unit import Unit


class CompanySelectionRenderer:
    """Renders company information in selection panel.

    Uses compact horizontal layout to maximize use of limited vertical space (100px).

    Attributes:
        panel_position: (x, y) position of selection panel
        panel_size: (width, height) size of selection panel
        font: Font for rendering text
        text_color: Text color
        compact_mode: Whether to use compact layout (always True)
    """

    TEXT_COLOR = (255, 255, 255)  # White
    BACKGROUND_COLOR = (40, 40, 40)  # Dark gray

    def __init__(
        self,
        panel_position: tuple[int, int],
        panel_size: tuple[int, int],
        font_size: int = 16,
    ):
        """Initialize company selection renderer.

        Args:
            panel_position: (x, y) position of selection panel
            panel_size: (width, height) size of selection panel
            font_size: Font size for text (default: 16)
        """
        self.panel_position = panel_position
        self.panel_size = panel_size
        self.text_color = self.TEXT_COLOR
        self.compact_mode = True

        # Initialize fonts
        self.font = pygame.font.Font(None, font_size)
        self.font_bold = pygame.font.Font(None, font_size + 2)

    def render(self, screen: pygame.Surface, company: Company) -> None:
        """Render company information to selection panel.

        Args:
            screen: Pygame surface to render to
            company: Company to display
        """
        # Render company name (bold, left side)
        self.render_compact_header(screen, f"Company: {company.id}", company)

        # Render unit details in horizontal format
        self.render_unit_list_horizontal(screen, company.get_all_units())

    def render_compact_header(self, screen: pygame.Surface, name: str, company: Company) -> None:
        """Render company name and zone information as compact header.

        Args:
            screen: Pygame surface to render to
            name: Company name
            company: Company object for zone information
        """
        # Render name on first line, left side
        x = self.panel_position[0] + 10  # 10px padding
        y = self.panel_position[1] + 10  # 10px from top

        # Company name
        text_surface = self.font_bold.render(name, True, self.text_color)
        screen.blit(text_surface, (x, y))

        # ZoC on same line (to the right of name)
        zoc_radius = company.zone_of_control_radius
        zoc_text = f"  ZoC: {zoc_radius} tiles"
        text_surface = self.font.render(zoc_text, True, self.text_color)
        name_width = self.font_bold.size(name)[0]
        screen.blit(text_surface, (x + name_width + 10, y))

    def render_unit_list_horizontal(self, screen: pygame.Surface, units: list[Unit]) -> None:
        """Render unit details in horizontal format.

        Args:
            screen: Pygame surface to render to
            units: List of units in company
        """
        # Start on second line
        x = self.panel_position[0] + 10  # 10px padding
        y = self.panel_position[1] + 35  # Below header

        # Format units compactly
        unit_strings = [self.format_unit_compact(unit) for unit in units]

        # Join with separators and render
        full_text = " | ".join(unit_strings[:4])  # Show first 4 units
        if len(unit_strings) > 4:
            full_text += " ..."

        # Render text
        text_surface = self.font.render(full_text, True, self.text_color)
        screen.blit(text_surface, (x, y))

        # If there are more units, render on third line
        if len(unit_strings) > 4:
            remaining_text = " | ".join(unit_strings[4:8])
            if len(unit_strings) > 8:
                remaining_text += " ..."

            text_surface = self.font.render(remaining_text, True, self.text_color)
            y += self.font.get_height() + 5
            screen.blit(text_surface, (x, y))

    def format_unit_compact(self, unit: Unit) -> str:
        """Format unit information compactly.

        Args:
            unit: Unit to format

        Returns:
            Formatted string like "Infantry (HP:100, ATK:10)"
        """
        return f"{unit.name} (HP:{unit.health}/{unit.max_health}, ATK:{unit.attack})"
