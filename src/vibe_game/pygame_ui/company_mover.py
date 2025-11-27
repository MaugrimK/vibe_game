"""Company movement logic for pygame UI.

Handles company movement validation and execution with error logging.
"""

from typing import TYPE_CHECKING

from vibe_game.units.company import Company

if TYPE_CHECKING:
    from vibe_game.interface.game_interface import GameInterface
    from vibe_game.pygame_ui.logs_panel import LogsPanel


class CompanyMover:
    """Handles company movement logic with validation and error logging.

    Attributes:
        selected_company: Currently selected company
        game_interface: Game interface for commands
        logs_panel: Logs panel for error messages
    """

    def __init__(self, game_interface: "GameInterface", logs_panel: "LogsPanel"):
        """Initialize company mover.

        Args:
            game_interface: Game interface for commands
            logs_panel: Logs panel for displaying errors
        """
        self.game_interface = game_interface
        self.logs_panel = logs_panel
        self.selected_company: Company | None = None

    def set_selected_company(self, company: Company) -> None:
        """Set the currently selected company.

        Args:
            company: Company to select for movement
        """
        self.selected_company = company

    def move_to(self, target_x: int, target_y: int) -> bool:
        """Move selected company to target position.

        Args:
            target_x: Target X grid coordinate
            target_y: Target Y grid coordinate

        Returns:
            True if move succeeded, False otherwise
        """
        if self.selected_company is None:
            return False

        if not self.is_valid_target(target_x, target_y):
            return False

        # Execute move
        return self.execute_move(self.selected_company, target_x, target_y)

    def is_valid_target(self, target_x: int, target_y: int) -> bool:
        """Validate target position for movement.

        Args:
            target_x: Target X grid coordinate
            target_y: Target Y grid coordinate

        Returns:
            True if target is valid, False otherwise (logs error)
        """
        # Check if map exists and position is valid
        if not self.game_interface.is_valid_map_position(target_x, target_y):
            self.log_error(f"Cannot move: position ({target_x}, {target_y}) is out of bounds")
            return False

        # Check if tile is occupied
        if self.is_tile_occupied(target_x, target_y):
            self.log_error(f"Cannot move: tile ({target_x}, {target_y}) is occupied")
            return False

        # Check if tile is accessible
        if not self.is_tile_accessible(target_x, target_y):
            self.log_error(f"Cannot move: tile ({target_x}, {target_y}) is impassable")
            return False

        return True

    def is_tile_occupied(self, x: int, y: int) -> bool:
        """Check if tile is occupied.

        Args:
            x: X grid coordinate
            y: Y grid coordinate

        Returns:
            True if tile is occupied, False otherwise
        """
        tile = self.game_interface.get_tile(x, y)
        if tile is None:
            return True

        return tile.occupant is not None

    def is_tile_accessible(self, x: int, y: int) -> bool:
        """Check if tile is accessible (passable terrain).

        Args:
            x: X grid coordinate
            y: Y grid coordinate

        Returns:
            True if tile is accessible, False otherwise
        """
        tile = self.game_interface.get_tile(x, y)
        if tile is None:
            return False

        # Check if tile is passable
        if not tile.passable:
            return False

        # Check terrain type (water and mountain are impassable)
        if tile.terrain_type in ("water", "mountain"):
            return False

        return True

    def execute_move(self, company: Company, target_x: int, target_y: int) -> bool:
        """Execute company movement.

        Args:
            company: Company to move
            target_x: Target X grid coordinate
            target_y: Target Y grid coordinate

        Returns:
            True if move succeeded, False otherwise
        """
        # Use game interface to move company
        # Success messages are logged automatically via action log
        result = self.game_interface.move_company_to(company.id, (target_x, target_y))

        # Display error messages only (success is logged via action log)
        if result.success:
            return True
        else:
            self.logs_panel.add_error(result.message)
            return False

    def log_error(self, message: str) -> None:
        """Log error message to logs panel.

        Args:
            message: Error message
        """
        self.logs_panel.add_error(message)
