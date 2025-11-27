"""Stats panel renderer for displaying faction statistics.

Renders side-by-side player and opponent statistics including economy,
settlements, and companies in the top-right panel.
"""

import pygame

from vibe_game.interface.data_types import FactionStats


class StatsPanel:
    """Renders the stats panel with player and opponent faction statistics.

    Displays two columns (player left, opponent right) with economy, settlements,
    and companies sections for each faction.

    Attributes:
        position: (x, y) position of panel
        size: (width, height) size of panel
        background_color: Background color for panel
        border_color: Border color for panel
        left_width: Width of left column (player)
        right_width: Width of right column (opponent)
        divider_width: Width of vertical divider line
        font: Regular font for content
        header_font: Bold font for section headers
    """

    def __init__(self, position: tuple[int, int], size: tuple[int, int]):
        """Initialize stats panel.

        Args:
            position: (x, y) position of top-left corner
            size: (width, height) size of panel
        """
        self.position = position
        self.size = size
        self.background_color = (40, 40, 40)  # Dark gray (FR-089)
        self.border_color = (255, 255, 255)  # White (FR-090)

        # Column layout (FR-087)
        self.left_width = size[0] // 2  # 450px for 900px panel
        self.right_width = size[0] - self.left_width
        self.divider_width = 1  # Thin divider (FR-088)

        # Initialize fonts (FR-121)
        self.font = pygame.font.Font(None, 15)  # Small-medium font for content
        self.header_font = pygame.font.Font(None, 17)  # Slightly larger for headers

        # Text colors
        self.text_color = (255, 255, 255)  # White (FR-117)

        # Indentation in pixels
        self.indent_base = 10  # ~2 spaces (FR-120)
        self.indent_nested = 20  # ~4 spaces (FR-120)

        # Line spacing
        self.line_height = 16  # Pixels between lines (reduced from 22)
        self.section_spacing = 22  # Spacing between sections (preserved)

    def render(
        self, screen: pygame.Surface, player_stats: FactionStats, opponent_stats: FactionStats
    ) -> None:
        """Render the stats panel with both faction columns.

        Args:
            screen: Pygame surface to render to
            player_stats: Player's faction statistics
            opponent_stats: Opponent's faction statistics
        """
        # Fill background (FR-089)
        panel_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, self.background_color, panel_rect)

        # Render left column (player)
        left_column_x = self.position[0]
        self._render_faction_column(screen, player_stats, left_column_x, self.left_width)

        # Render vertical divider (FR-088)
        divider_x = self.position[0] + self.left_width
        pygame.draw.line(
            screen,
            self.border_color,
            (divider_x, self.position[1]),
            (divider_x, self.position[1] + self.size[1]),
            self.divider_width,
        )

        # Render right column (opponent)
        right_column_x = self.position[0] + self.left_width + self.divider_width
        self._render_faction_column(
            screen, opponent_stats, right_column_x, self.right_width - self.divider_width
        )

        # Render border around entire panel (FR-090)
        pygame.draw.rect(screen, self.border_color, panel_rect, 1)

    def _render_faction_column(
        self, screen: pygame.Surface, faction_stats: FactionStats, column_x: int, column_width: int
    ) -> None:
        """Render a single faction's stats column.

        Args:
            screen: Pygame surface to render to
            faction_stats: Faction statistics to display
            column_x: X position for column start
            column_width: Width of the column
        """
        current_y = self.position[1] + 10  # Start 10px from top

        # Faction header with faction color (FR-119)
        header_text = f"=== {faction_stats.faction_name} ==="
        header_surface = self.header_font.render(header_text, True, faction_stats.faction_color)
        screen.blit(header_surface, (column_x + 5, current_y))
        current_y += self.section_spacing  # Extra space after header

        # Economy section (FR-092)
        economy_lines = self._format_economy_section(faction_stats)
        for line in economy_lines:
            if line.strip() == "":
                current_y += self.section_spacing  # Section spacing for blank lines
                continue

            # Check if this is a header line
            is_header = line.strip().endswith(":")

            if is_header:
                # Bold header (FR-118)
                text_surface = self.header_font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5, current_y))
            else:
                # Regular content with indentation
                indent = self.indent_base if line.startswith("  ") else 0
                text_surface = self.font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5 + indent, current_y))

            current_y += self.line_height

        # Settlements section (FR-102)
        settlements_lines = self._format_settlements_section(faction_stats)
        for line in settlements_lines:
            # Break if we exceed panel height
            if current_y >= self.position[1] + self.size[1] - 10:
                break

            if line.strip() == "":
                current_y += self.section_spacing
                continue

            is_header = line.strip().startswith("Settlements")
            is_nested = line.startswith("    ")  # 4-space indent for components

            if is_header:
                text_surface = self.header_font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5, current_y))
            else:
                indent = self.indent_nested if is_nested else self.indent_base
                text_surface = self.font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5 + indent, current_y))

            current_y += self.line_height

        # Companies section (FR-109)
        companies_lines = self._format_companies_section(faction_stats)
        for line in companies_lines:
            # Break if we exceed panel height
            if current_y >= self.position[1] + self.size[1] - 10:
                break

            if line.strip() == "":
                current_y += self.section_spacing
                continue

            is_header = line.strip().startswith("Companies")
            is_nested = line.startswith("    ")  # 4-space indent for units

            if is_header:
                text_surface = self.header_font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5, current_y))
            else:
                indent = self.indent_nested if is_nested else self.indent_base
                text_surface = self.font.render(line.strip(), True, self.text_color)
                screen.blit(text_surface, (column_x + 5 + indent, current_y))

            current_y += self.line_height

    def _format_economy_section(self, faction_stats: FactionStats) -> list[str]:
        """Format the economy section for a faction.

        Args:
            faction_stats: Faction statistics to display economy for

        Returns:
            List of formatted lines for economy section
        """
        lines: list[str] = []

        # Section header (FR-092)
        lines.append("Economy:")

        # Split resources into two rows: gold/wood/stone on first row, iron/mana on second row
        first_row_resources = []  # gold, wood, stone
        second_row_resources = []  # iron, mana

        for resource_info in faction_stats.resources:
            stockpile = int(resource_info.stockpile)
            net_rate = resource_info.net_rate

            # Format with + or - sign (FR-097, FR-098, FR-099)
            if net_rate >= 0:
                rate_str = f"+{net_rate}"
            else:
                rate_str = str(net_rate)  # Negative sign already included

            # Special formatting for gold: show total rate in square brackets, base rate in round
            if resource_info.name.lower() == "gold" and resource_info.total_rate is not None:
                total_rate = resource_info.total_rate
                if total_rate >= 0:
                    total_rate_str = f"+{total_rate}"
                else:
                    total_rate_str = str(total_rate)
                resource_str = f"{resource_info.name} {stockpile}[{total_rate_str}]({rate_str})"
            else:
                resource_str = f"{resource_info.name} {stockpile}({rate_str})"

            # Split resources by name
            if resource_info.name.lower() in ("gold", "wood", "stone"):
                first_row_resources.append(resource_str)
            else:  # iron, mana
                second_row_resources.append(resource_str)

        # First row: gold, wood, stone
        lines.append(f"  {' '.join(first_row_resources)}")

        # Second row: iron, mana
        lines.append(f"  {' '.join(second_row_resources)}")

        # Company count and support limit (FR-100)
        lines.append(f"  Companies: {faction_stats.company_count}/{faction_stats.support_limit}")

        lines.append("")  # Blank line (FR-101)

        return lines

    def _format_settlements_section(self, faction_stats: FactionStats) -> list[str]:
        """Format the settlements section for a faction.

        Args:
            faction_stats: Faction statistics to display settlements for

        Returns:
            List of formatted lines for settlements section
        """
        lines: list[str] = []

        # Section header with settlement count (FR-102)
        settlement_count = len(faction_stats.settlements)
        lines.append(f"Settlements ({settlement_count}):")

        # If no settlements, show placeholder (FR-103)
        if settlement_count == 0:
            lines.append("  None")
            lines.append("")
            return lines

        # Format each settlement (FR-104)
        for settlement in faction_stats.settlements:
            name = settlement.name
            pos = settlement.position
            level = settlement.level

            lines.append(f"  {name} @ {pos} - Lvl {level}")

            # Component list with indentation (FR-105, FR-106, FR-107)
            if settlement.components:
                components_str = ", ".join(settlement.components)
                lines.append(f"    Components: {components_str}")
            else:
                lines.append("    Components: None")

        lines.append("")  # Blank line (FR-108)

        return lines

    def _format_companies_section(self, faction_stats: FactionStats) -> list[str]:
        """Format the companies section for a faction.

        Args:
            faction_stats: Faction statistics to display companies for

        Returns:
            List of formatted lines for companies section
        """
        lines: list[str] = []

        # Section header with company count (FR-109)
        company_count = len(faction_stats.companies)
        lines.append(f"Companies ({company_count}):")

        # If no companies, show placeholder (FR-110)
        if company_count == 0:
            lines.append("  None")
            lines.append("")
            return lines

        # Format each company (FR-111)
        for company in faction_stats.companies:
            company_id = company.id
            pos = company.position

            # Total attack and defense from formatted stats
            total_atk = company.total_attack
            total_def = company.total_defense

            lines.append(f"  {company_id} @ {pos} - A:{total_atk} D:{total_def}")

            # Individual unit stats: HP (current/max), Atk, Def
            for unit in company.units:
                lines.append(
                    f"    {unit.role}: {unit.name} HP:{unit.health}/{unit.max_health} "
                    f"A:{unit.attack} D:{unit.defense}"
                )

        lines.append("")  # Blank line (FR-116)

        return lines
