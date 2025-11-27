"""Settlement selection renderer for pygame UI.

Renders settlement information in selection panel using compact horizontal split layout.
Left side shows text info, right side shows action buttons in horizontal row.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING

import pygame

from vibe_game.pygame_ui.building_button import BuildingButton, UpgradeButton
from vibe_game.pygame_ui.hire_company_button import (
    CompanyTemplateButton,
    HireCompanyButton,
    load_company_templates,
)
from vibe_game.settlements.settlement import Settlement

if TYPE_CHECKING:
    from vibe_game.interface.game_interface import GameInterface
    from vibe_game.pygame_ui.logs_panel import LogsPanel


class SettlementSelectionRenderer:
    """Renders settlement information in selection panel.

    Simple layout:
    - Top-left: settlement name only
    - Bottom-right: action buttons in horizontal row

    Attributes:
        panel_position: (x, y) position of selection panel
        panel_size: (width, height) size of selection panel
        font: Font for rendering text
        text_color: Text color
        building_buttons: List of building buttons
        upgrade_button: Upgrade button
        button_spacing: Spacing between buttons
        logs_panel: Logs panel for error messages
    """

    TEXT_COLOR = (255, 255, 255)  # White
    BACKGROUND_COLOR = (40, 40, 40)  # Dark gray

    def __init__(
        self,
        panel_position: tuple[int, int],
        panel_size: tuple[int, int],
        logs_panel: "LogsPanel",
        font_size: int = 16,
    ):
        """Initialize settlement selection renderer.

        Args:
            panel_position: (x, y) position of selection panel
            panel_size: (width, height) size of selection panel
            logs_panel: Logs panel for error messages
            font_size: Font size for text (default: 16)
        """
        self.panel_position = panel_position
        self.panel_size = panel_size
        self.text_color = self.TEXT_COLOR
        self.logs_panel = logs_panel

        # Button configuration
        self.button_spacing = 2  # Tight spacing to fit more buttons

        # Initialize fonts
        self.font = pygame.font.Font(None, font_size)
        self.font_bold = pygame.font.Font(None, font_size + 2)

        # Button lists (populated per settlement)
        self.building_buttons: list[BuildingButton] = []
        self.upgrade_button: UpgradeButton | None = None
        self.hire_company_button: HireCompanyButton | None = None
        self.company_template_buttons: list[CompanyTemplateButton] = []
        self.show_template_selection = False

    def render(
        self, screen: pygame.Surface, settlement: Settlement, game_interface: "GameInterface"
    ) -> None:
        """Render settlement information to selection panel.

        Args:
            screen: Pygame surface to render to
            settlement: Settlement to display
            game_interface: Game interface for commands
        """
        # Render settlement name at top-left
        self.render_settlement_name(screen, settlement)

        # Render action buttons at bottom-right
        self.render_button_row(screen, settlement, game_interface)

    def render_settlement_name(self, screen: pygame.Surface, settlement: Settlement) -> None:
        """Render settlement name and zone information at top-left.

        Args:
            screen: Pygame surface to render to
            settlement: Settlement to display
        """
        x = self.panel_position[0] + 10  # 10px padding
        y = self.panel_position[1] + 10  # 10px from top

        # Settlement name
        name_text = settlement.name
        text_surface = self.font_bold.render(name_text, True, self.text_color)
        screen.blit(text_surface, (x, y))
        y += 22  # Move down for next line

        # Zone information
        zos_radius = settlement.zone_of_supply_radius
        zop_radius = settlement.zone_of_population_radius
        zones_text = f"ZoS: {zos_radius} tiles  ZoP: {zop_radius} tiles"
        text_surface = self.font.render(zones_text, True, self.text_color)
        screen.blit(text_surface, (x, y))

    def render_button_row(
        self,
        screen: pygame.Surface,
        settlement: Settlement,
        game_interface: "GameInterface",
    ) -> None:
        """Render action buttons on right side.

        Args:
            screen: Pygame surface to render to
            settlement: Settlement to display buttons for
            game_interface: Game interface for commands
        """
        # Only show buttons if settlement belongs to player
        if self._is_player_settlement(settlement, game_interface):
            # Create buttons for this settlement
            self.create_building_buttons_horizontal(settlement, game_interface)
            self.create_hire_company_button(settlement, game_interface)

            # Render all building buttons
            for button in self.building_buttons:
                button.render(screen)

            # Render upgrade button
            if self.upgrade_button:
                self.upgrade_button.render(screen)

            # Render hire company button or template buttons
            if self.show_template_selection:
                # Render template buttons
                for template_button in self.company_template_buttons:
                    template_button.render(screen)
            elif self.hire_company_button:
                # Render hire company button
                self.hire_company_button.render(screen)
        else:
            # For AI settlements, show a message instead of buttons
            x = self.panel_position[0] + self.panel_size[0] - 150  # Right side
            y = self.panel_position[1] + self.panel_size[1] - 30  # Bottom
            text = "Enemy Settlement"
            text_surface = self.font.render(text, True, (255, 100, 100))  # Light red
            screen.blit(text_surface, (x, y))

    def create_building_buttons_horizontal(
        self, settlement: Settlement, game_interface: "GameInterface"
    ) -> None:
        """Create building buttons in horizontal row.

        Args:
            settlement: Settlement to create buttons for
            game_interface: Game interface for commands
        """
        # Clear existing buttons
        self.building_buttons.clear()
        self.upgrade_button = None

        # Get available buildings from game rules (same logic as CLI)
        available_buildings = self._get_available_buildings(settlement)

        # Check if settlement has available slots
        has_available_slots = len(settlement.components) < settlement.component_slots

        # Count total buttons to position them from right edge
        button_size = 50  # 50x50 buttons
        num_building_buttons = 0
        if available_buildings and has_available_slots:
            # Calculate max building buttons that fit
            max_buttons = (self.panel_size[0] - 20) // (button_size + self.button_spacing)
            # Reserve space for Upgrade button
            num_building_buttons = min(len(available_buildings), max_buttons - 1)

        # Count upgrade button
        has_upgrade = settlement.upgrade_level < 5
        total_buttons = num_building_buttons + (1 if has_upgrade else 0)

        # Calculate total width needed for all buttons
        total_width = total_buttons * button_size + (total_buttons - 1) * self.button_spacing

        # Position buttons in bottom-right corner (10px padding from edges)
        button_start_x = self.panel_position[0] + self.panel_size[0] - total_width - 10
        button_y = self.panel_position[1] + self.panel_size[1] - button_size - 10

        # Only create building buttons if there are both available buildings and slots
        if available_buildings and has_available_slots:
            available_buildings = available_buildings[:num_building_buttons]

            # Create building buttons
            for i, building_config in enumerate(available_buildings):
                button_x = button_start_x + (i * (button_size + self.button_spacing))
                button = BuildingButton(
                    position=(button_x, button_y),
                    building_type=building_config.type,
                    label=building_config.name,
                    callback=self._create_building_callback(building_config.type, game_interface),
                    size=(button_size, button_size),
                )
                self.building_buttons.append(button)

        # Create upgrade button at end of row (only if not at max level)
        if has_upgrade:
            upgrade_x = button_start_x + (
                len(self.building_buttons) * (button_size + self.button_spacing)
            )
            self.upgrade_button = UpgradeButton(
                position=(upgrade_x, button_y),
                callback=self._create_upgrade_callback(game_interface),
                size=(button_size, button_size),
            )

    def create_hire_company_button(
        self, settlement: Settlement, game_interface: "GameInterface"
    ) -> None:
        """Create hire company button in bottom-left corner.

        Only visible if support limit not reached.

        Args:
            settlement: Settlement to create button for
            game_interface: Game interface for commands
        """
        # Clear existing hire button
        self.hire_company_button = None

        # Get player faction
        player_faction = None
        for faction in game_interface.get_all_factions():
            if not faction.is_ai:
                player_faction = faction
                break

        if player_faction is None:
            return

        # Check if player can recruit more companies (support limit)
        if len(player_faction.companies) >= player_faction.support_limit:
            return

        # Position button in bottom-left corner
        button_size = 50
        button_x = self.panel_position[0] + 10  # 10px padding from left
        # 10px from bottom
        button_y = self.panel_position[1] + self.panel_size[1] - button_size - 10

        # Create hire company button
        self.hire_company_button = HireCompanyButton(
            position=(button_x, button_y),
            callback=self._create_hire_company_callback(game_interface),
            size=(button_size, button_size),
        )

    def create_template_buttons(
        self, settlement: Settlement, game_interface: "GameInterface"
    ) -> None:
        """Create company template selection buttons.

        Replaces hire company button with template selection buttons.

        Args:
            settlement: Settlement to create buttons for
            game_interface: Game interface for commands
        """
        # Clear existing template buttons
        self.company_template_buttons.clear()

        # Load templates
        templates = load_company_templates()
        if not templates:
            return

        # Position buttons in bottom-left area (replacing hire button)
        button_size = 50
        button_spacing = 2
        button_start_x = self.panel_position[0] + 10  # 10px padding from left
        # 10px from bottom
        button_y = self.panel_position[1] + self.panel_size[1] - button_size - 10

        # Create template buttons (limit to fit in panel)
        max_buttons = (self.panel_size[0] - 20) // (button_size + button_spacing)
        for i, template in enumerate(templates[:max_buttons]):
            # Extract template values with proper type assertions
            template_name = str(template["name"])
            composition: dict[str, list[str]] = template["composition"]  # type: ignore[assignment]
            cost_value = template.get("cost", 150)
            cost = int(cost_value) if isinstance(cost_value, int | str) else 150

            button_x = button_start_x + (i * (button_size + button_spacing))
            button = CompanyTemplateButton(
                position=(button_x, button_y),
                template_name=template_name,
                composition=composition,
                cost=cost,
                callback=self._create_template_callback(template_name, game_interface),
                size=(button_size, button_size),
            )
            self.company_template_buttons.append(button)

    def _is_player_settlement(
        self, settlement: Settlement, game_interface: "GameInterface"
    ) -> bool:
        """Check if settlement belongs to the player.

        Args:
            settlement: Settlement to check
            game_interface: Game interface for commands

        Returns:
            True if settlement belongs to player, False otherwise
        """
        # Find player faction (first non-AI faction)
        for faction in game_interface.get_all_factions():
            if not faction.is_ai:
                return settlement.owner.id == faction.id
        return False

    def _get_available_buildings(self, settlement: Settlement) -> list:
        """Get list of building types that can be built in this settlement.

        Filters out building types that are already installed.

        Args:
            settlement: Settlement to check available buildings for

        Returns:
            List of ComponentConfig objects for buildings that can be built
        """
        from pathlib import Path

        from vibe_game.config.loader import load_all_components

        try:
            # Get project root (go up from src/vibe_game/pygame_ui/)
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            components_dir = project_root / "data" / "components"

            all_components = load_all_components(components_dir)
            installed_types = {comp.type for comp in settlement.components}

            available = [
                config
                for type_id, config in all_components.items()
                if type_id not in installed_types
            ]

            return available
        except Exception as e:
            # Log error and return empty list
            self.logs_panel.add_error(f"Failed to load building list: {e}")
            return []

    def _create_building_callback(
        self, building_type: str, game_interface: "GameInterface"
    ) -> Callable[["Settlement", "GameInterface"], None]:
        """Create callback function for building button.

        Args:
            building_type: Type of building to construct
            game_interface: Game interface for commands

        Returns:
            Callback function
        """

        def callback(settlement: Settlement, _game_interface: "GameInterface") -> None:
            """Handle building construction.

            Args:
                settlement: Settlement to build in
                _game_interface: Game interface (not used, passed by button)
            """
            # Use game_interface from closure
            # Success messages are logged automatically via action log
            result = game_interface.build_component(settlement.name, building_type)

            # Display error messages only (success is logged via action log)
            if not result.success:
                self.logs_panel.add_error(result.message)

        return callback

    def _create_upgrade_callback(
        self, game_interface: "GameInterface"
    ) -> Callable[["Settlement", "GameInterface"], None]:
        """Create callback function for upgrade button.

        Args:
            game_interface: Game interface for commands

        Returns:
            Callback function
        """

        def callback(settlement: Settlement, _game_interface: "GameInterface") -> None:
            """Handle settlement upgrade.

            Args:
                settlement: Settlement to upgrade
                _game_interface: Game interface (not used, passed by button)
            """
            # Use game_interface from closure
            # Success messages are logged automatically via action log
            result = game_interface.upgrade_settlement(settlement.name)

            # Display error messages only (success is logged via action log)
            if not result.success:
                self.logs_panel.add_error(result.message)

        return callback

    def _create_hire_company_callback(
        self, game_interface: "GameInterface"
    ) -> Callable[["Settlement", "GameInterface"], None]:
        """Create callback function for hire company button.

        Args:
            game_interface: Game interface for commands

        Returns:
            Callback function
        """

        def callback(settlement: Settlement, _game_interface: "GameInterface") -> None:
            """Handle hire company button click.

            Shows template selection buttons.

            Args:
                settlement: Settlement to hire company from
                _game_interface: Game interface (not used, passed by button)
            """
            # Show template selection
            self.show_template_selection = True
            # Use game_interface from closure
            self.create_template_buttons(settlement, game_interface)

        return callback

    def _create_template_callback(
        self, template_name: str, game_interface: "GameInterface"
    ) -> Callable[["Settlement", "GameInterface"], None]:
        """Create callback function for company template button.

        Args:
            template_name: Name of company template
            game_interface: Game interface for commands

        Returns:
            Callback function
        """

        def callback(settlement: Settlement, _game_interface: "GameInterface") -> None:
            """Handle company template selection and recruitment.

            Args:
                settlement: Settlement to hire company from
                _game_interface: Game interface (not used, passed by button)
            """
            # Use game_interface from closure
            # Success messages are logged automatically via action log
            result = game_interface.recruit_company(settlement.name, template_name)

            # Display error messages only (success is logged via action log)
            if result.success:
                # Hide template selection on success
                self.show_template_selection = False
                self.company_template_buttons.clear()
            else:
                self.logs_panel.add_error(result.message)

        return callback

    def handle_button_click(
        self,
        mouse_pos: tuple[int, int],
        settlement: Settlement,
        game_interface: "GameInterface",
    ) -> bool:
        """Handle button click events.

        Args:
            mouse_pos: Mouse position (x, y)
            settlement: Current settlement
            game_interface: Game interface for commands

        Returns:
            True if a button was clicked, False otherwise
        """
        # Only handle button clicks for player settlements
        if not self._is_player_settlement(settlement, game_interface):
            return False

        # Check if template selection is active
        if self.show_template_selection:
            # Check template buttons
            for template_button in self.company_template_buttons:
                if template_button.is_hovered(mouse_pos):
                    template_button.on_click(settlement, game_interface)
                    return True
            # If clicking outside template buttons, dismiss template selection
            self.show_template_selection = False
            self.company_template_buttons.clear()
            return False

        # Check building buttons
        for button in self.building_buttons:
            if button.is_hovered(mouse_pos):
                button.on_click(settlement, game_interface)
                return True

        # Check upgrade button
        if self.upgrade_button and self.upgrade_button.is_hovered(mouse_pos):
            self.upgrade_button.on_click(settlement, game_interface)
            return True

        # Check hire company button
        if self.hire_company_button and self.hire_company_button.is_hovered(mouse_pos):
            self.hire_company_button.on_click(settlement, game_interface)
            return True

        return False

    def handle_mouse_motion(
        self, mouse_pos: tuple[int, int], settlement: Settlement, game_interface: "GameInterface"
    ) -> None:
        """Handle mouse motion for button hover states.

        Args:
            mouse_pos: Mouse position (x, y)
            settlement: Current settlement
            game_interface: Game interface for commands
        """
        # Only handle hover for player settlements
        if not self._is_player_settlement(settlement, game_interface):
            return

        # Update template button hover states if active
        if self.show_template_selection:
            for template_button in self.company_template_buttons:
                if template_button.is_hovered(mouse_pos):
                    template_button.set_state("hover")
                elif template_button.state == "hover":
                    template_button.set_state("normal")
            return

        # Update building button hover states
        for button in self.building_buttons:
            if button.is_hovered(mouse_pos):
                button.set_state("hover")
            elif button.state == "hover":
                button.set_state("normal")

        # Update upgrade button hover state
        if self.upgrade_button:
            if self.upgrade_button.is_hovered(mouse_pos):
                self.upgrade_button.set_state("hover")
            elif self.upgrade_button.state == "hover":
                self.upgrade_button.set_state("normal")

        # Update hire company button hover state
        if self.hire_company_button:
            if self.hire_company_button.is_hovered(mouse_pos):
                self.hire_company_button.set_state("hover")
            elif self.hire_company_button.state == "hover":
                self.hire_company_button.set_state("normal")

    def update(self, dt: float) -> None:
        """Update button states (for pressed state auto-reset).

        Args:
            dt: Time elapsed since last frame in seconds
        """
        # Update building buttons
        for button in self.building_buttons:
            button.update(dt)

        # Update upgrade button
        if self.upgrade_button:
            self.upgrade_button.update(dt)

        # Update hire company button
        if self.hire_company_button:
            self.hire_company_button.update(dt)

        # Update template buttons
        for template_button in self.company_template_buttons:
            template_button.update(dt)
