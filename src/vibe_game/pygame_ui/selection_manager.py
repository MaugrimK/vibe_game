"""Selection state management for pygame UI.

Manages entity selection state, map click detection, and coordinates selection changes.
"""

from typing import TYPE_CHECKING, Literal

from vibe_game.settlements.settlement import Settlement
from vibe_game.units.company import Company

if TYPE_CHECKING:
    from vibe_game.game_loop.game_state import GameState
    from vibe_game.pygame_ui.camera import Camera


class SelectionManager:
    """Manages current selection state and coordinates selection changes.

    Attributes:
        selected_type: Type of selected entity (company, settlement, or None)
        selected_entity: Reference to selected entity (Company | Settlement | None)
        game_state: Reference to game state
        player_faction_id: ID of the player's faction (None if no player faction found)
    """

    def __init__(self, game_state: "GameState", player_faction_id: str | None = None):
        """Initialize selection manager.

        Args:
            game_state: Reference to game state
            player_faction_id: ID of player's faction (optional, will auto-detect if None)
        """
        self.game_state = game_state
        self.selected_type: Literal["company", "settlement"] | None = None
        self.selected_entity: Company | Settlement | None = None

        # Get player faction ID
        self.player_faction_id: str | None
        if player_faction_id:
            self.player_faction_id = player_faction_id
        else:
            # Find first non-AI faction
            self.player_faction_id = None
            for faction in game_state.factions:
                if not faction.is_ai:
                    self.player_faction_id = faction.id
                    break

    def handle_map_click(
        self,
        screen_pos: tuple[int, int],
        camera: "Camera",
        tile_size: int,
    ) -> bool:
        """Handle map click and update selection state.

        Args:
            screen_pos: Screen coordinates (x, y) of click
            camera: Camera for coordinate conversion
            tile_size: Size of tiles in pixels (unused for dimetric, kept for compatibility)

        Returns:
            True if selection changed, False otherwise
        """
        # Convert screen coordinates to world grid coordinates using dimetric projection
        if self.game_state.map is None:
            return False
        tile_coords = camera.get_tile_at_screen_pos_dimetric(
            screen_pos[0], screen_pos[1], self.game_state.map.width, self.game_state.map.height
        )
        if tile_coords is None:
            # Click was not inside any diamond
            if self.selected_type == "company":
                # Don't clear selection yet (movement will be handled separately)
                return False
            else:
                self.clear_selection()
                return True
        grid_x, grid_y = tile_coords

        # Query game state for entity at position
        entity = self.get_entity_at_position(grid_x, grid_y)

        if entity is not None:
            # Select entity
            self.select_entity(entity)
            return True
        else:
            # If no entity and company is selected, handle movement
            if self.selected_type == "company":
                # Movement will be handled separately by CompanyMover
                # Don't clear selection yet
                return False
            else:
                # Clear selection when clicking empty terrain
                self.clear_selection()
                return True

    def get_entity_at_position(self, world_x: int, world_y: int) -> Company | Settlement | None:
        """Get entity at world grid position.

        Args:
            world_x: World X coordinate (grid)
            world_y: World Y coordinate (grid)

        Returns:
            Entity at position (Company or Settlement), or None if no entity
        """
        if self.game_state.map is None:
            return None

        # Validate coordinates are within bounds
        if (
            world_x < 0
            or world_x >= self.game_state.map.width
            or world_y < 0
            or world_y >= self.game_state.map.height
        ):
            return None

        # Get tile at position
        tile = self.game_state.map.get_tile(world_x, world_y)
        if tile is None:
            return None

        # Return occupant if it's a Company or Settlement
        if isinstance(tile.occupant, Company | Settlement):
            return tile.occupant

        return None

    def select_entity(self, entity: Company | Settlement) -> None:
        """Select an entity.

        Args:
            entity: Entity to select (Company or Settlement)
        """
        if isinstance(entity, Company):
            self.selected_type = "company"
            self.selected_entity = entity
        elif isinstance(entity, Settlement):
            self.selected_type = "settlement"
            self.selected_entity = entity

    def clear_selection(self) -> None:
        """Clear current selection."""
        self.selected_type = None
        self.selected_entity = None

    def get_selected_entity(self) -> Company | Settlement | None:
        """Get currently selected entity.

        Returns:
            Selected entity or None
        """
        return self.selected_entity

    def is_entity_selected(self) -> bool:
        """Check if an entity is currently selected.

        Returns:
            True if entity is selected, False otherwise
        """
        return self.selected_entity is not None

    def is_player_entity(self, entity: Company | Settlement) -> bool:
        """Check if an entity belongs to the player.

        Args:
            entity: Entity to check

        Returns:
            True if entity belongs to player, False otherwise
        """
        if self.player_faction_id is None:
            return False

        if isinstance(entity, Company):
            return entity.owner_id == self.player_faction_id
        elif isinstance(entity, Settlement):
            return entity.owner.id == self.player_faction_id

        return False
