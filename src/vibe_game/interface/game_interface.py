"""Unified game interface for all game interactions.

Provides a single API layer that all UIs (pygame, CLI, tests) interact with.
Commands modify game state, queries return formatted data.
"""

from pathlib import Path
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from vibe_game.economy.resources import Faction
    from vibe_game.map.tile import Tile
    from vibe_game.settlements.settlement import Settlement
    from vibe_game.units.company import Company

from vibe_game.config.loader import load_all_components, load_all_units
from vibe_game.exceptions import InsufficientResourcesError, SupportLimitExceededError
from vibe_game.game_loop.game_state import GameState
from vibe_game.interface.data_types import (
    AvailableBuilding,
    CommandResult,
    CompanyDisplayInfo,
    CompanyTemplate,
    FactionStats,
    FormattedLogEntry,
    MapState,
    SettlementDisplayInfo,
)
from vibe_game.interface.formatters import Formatters
from vibe_game.settlements.components import add_component
from vibe_game.settlements.settlement import calculate_upgrade_cost, upgrade_settlement
from vibe_game.units.company import move_company, recruit_company


class GameInterface:
    """Unified interface for all game interactions.

    Provides commands for game actions and queries for game state.
    All UIs (pygame, CLI, tests) should interact through this interface.
    """

    SUCCESS_COLOR = (100, 255, 100)  # Light green
    ERROR_COLOR = (255, 100, 100)  # Light red

    def __init__(self, game_state: GameState):
        """Initialize interface with game state.

        Args:
            game_state: Game state to wrap
        """
        self.game_state = game_state
        self._formatters = Formatters()

    # ==================== COMMANDS ====================
    # Commands modify game state and return results

    def end_turn(self) -> CommandResult:
        """Execute end turn logic.

        Updates economy, checks for ZoC overlaps to trigger new combat,
        resolves active combat, runs AI turns, increments turn counter.

        Returns:
            CommandResult with success status and messages
        """
        from vibe_game.ai.ai_player import make_ai_decision
        from vibe_game.economy.production import update_economy
        from vibe_game.game_loop.game_state import (
            _check_zoc_overlaps_and_trigger_combat,
            _process_active_combats,
        )

        try:
            # Update economy for all factions
            for faction in self.game_state.factions:
                update_economy(faction)

            # Check for ZoC overlaps and trigger new combat
            _check_zoc_overlaps_and_trigger_combat(self.game_state)

            # Resolve active combat
            _process_active_combats(self.game_state)

            # Run AI turns
            for faction in self.game_state.factions:
                if faction.is_ai:
                    # Get AI decision and execute through interface
                    make_ai_decision(faction, self.game_state, self)

            # Increment turn
            self.game_state.tick_count += 1

            # Log turn end
            self.game_state.action_log.log_event(
                event_type="turn_end",
                actor="Player",  # Use "Player" as actor for turn end
                turn=self.game_state.tick_count,
                details={},
            )

            return CommandResult(
                success=True,
                message=f"Turn {self.game_state.tick_count} completed",
                message_color=self.SUCCESS_COLOR,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to end turn: {e}",
                message_color=self.ERROR_COLOR,
            )

    def build_component(
        self,
        settlement_id: str,
        component_type: str,
    ) -> CommandResult:
        """Build a component at a settlement.

        Args:
            settlement_id: ID/name of settlement to build at
            component_type: Type of component to build

        Returns:
            CommandResult with success status and message
        """
        try:
            # Find settlement
            settlement = self._find_settlement(settlement_id)
            if not settlement:
                return CommandResult(
                    success=False,
                    message=f"Settlement {settlement_id} not found",
                    message_color=self.ERROR_COLOR,
                )

            # Load component config
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            components_dir = project_root / "data" / "components"
            all_components = load_all_components(components_dir)

            if component_type not in all_components:
                return CommandResult(
                    success=False,
                    message=f"Unknown component type: {component_type}",
                    message_color=self.ERROR_COLOR,
                )

            component_config = all_components[component_type]

            # Validate slots
            if len(settlement.components) >= settlement.component_slots:
                return CommandResult(
                    success=False,
                    message=f"No available slots in {settlement.name} "
                    f"({len(settlement.components)}/{settlement.component_slots})",
                    message_color=self.ERROR_COLOR,
                )

            # Validate gold
            if settlement.owner.resources["gold"].stockpile < component_config.cost_gold:
                return CommandResult(
                    success=False,
                    message=f"Insufficient gold to build {component_config.name} "
                    f"(need {component_config.cost_gold}, "
                    f"have {settlement.owner.resources['gold'].stockpile})",
                    message_color=self.ERROR_COLOR,
                )

            # Execute build
            add_component(
                settlement=settlement,
                faction=settlement.owner,
                component_type=component_config.type,
                component_name=component_config.name,
                cost_gold=component_config.cost_gold,
                production=component_config.production,
                support_contribution=component_config.support_contribution,
                build_time=component_config.build_time,
            )

            # Log build event
            self.game_state.action_log.log_event(
                event_type="build",
                actor="Player" if not settlement.owner.is_ai else "Opponent",
                turn=self.game_state.tick_count,
                details={
                    "component_type": component_config.name,
                    "settlement_name": settlement.name,
                },
            )

            # Success
            production_info = ", ".join(
                [f"{k}+{v}" for k, v in component_config.production.items()]
            )
            return CommandResult(
                success=True,
                message=f"{component_config.name} built at {settlement.name} "
                f"(production: {production_info})",
                message_color=self.SUCCESS_COLOR,
            )

        except InsufficientResourcesError as e:
            return CommandResult(
                success=False,
                message=str(e),
                message_color=self.ERROR_COLOR,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to build component: {e}",
                message_color=self.ERROR_COLOR,
            )

    def upgrade_settlement(self, settlement_id: str) -> CommandResult:
        """Upgrade a settlement.

        Args:
            settlement_id: ID/name of settlement to upgrade

        Returns:
            CommandResult with success status and message
        """
        try:
            # Find settlement
            settlement = self._find_settlement(settlement_id)
            if not settlement:
                return CommandResult(
                    success=False,
                    message=f"Settlement {settlement_id} not found",
                    message_color=self.ERROR_COLOR,
                )

            # Validate max level
            if settlement.upgrade_level >= 5:
                return CommandResult(
                    success=False,
                    message=f"{settlement.name} is already at max level (5)",
                    message_color=self.ERROR_COLOR,
                )

            # Calculate cost
            cost = calculate_upgrade_cost(settlement)

            # Validate gold
            if settlement.owner.resources["gold"].stockpile < cost:
                return CommandResult(
                    success=False,
                    message=f"Insufficient gold to upgrade {settlement.name} "
                    f"(need {cost}, have {settlement.owner.resources['gold'].stockpile})",
                    message_color=self.ERROR_COLOR,
                )

            # Upgrade settlement
            upgrade_settlement(settlement, settlement.owner, cost)

            # Log upgrade event
            self.game_state.action_log.log_event(
                event_type="upgrade",
                actor="Player" if not settlement.owner.is_ai else "Opponent",
                turn=self.game_state.tick_count,
                details={
                    "settlement_name": settlement.name,
                    "new_level": settlement.upgrade_level,
                    "new_slots": settlement.component_slots,
                },
            )

            # Success
            return CommandResult(
                success=True,
                message=f"{settlement.name} upgraded to level {settlement.upgrade_level}",
                message_color=self.SUCCESS_COLOR,
            )

        except InsufficientResourcesError as e:
            return CommandResult(
                success=False,
                message=str(e),
                message_color=self.ERROR_COLOR,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to upgrade settlement: {e}",
                message_color=self.ERROR_COLOR,
            )

    def recruit_company(
        self,
        settlement_id: str,
        template_name: str,
    ) -> CommandResult:
        """Recruit a company at a settlement.

        Args:
            settlement_id: ID/name of settlement to recruit from
            template_name: Name of company template

        Returns:
            CommandResult with success status and message
        """
        try:
            # Find settlement
            settlement = self._find_settlement(settlement_id)
            if not settlement:
                return CommandResult(
                    success=False,
                    message=f"Settlement {settlement_id} not found",
                    message_color=self.ERROR_COLOR,
                )

            player_faction = settlement.owner

            # Load templates
            from vibe_game.pygame_ui.hire_company_button import load_company_templates

            templates = load_company_templates()
            template = None
            for tmpl in templates:
                if tmpl["name"] == template_name:
                    template = tmpl
                    break

            if not template:
                return CommandResult(
                    success=False,
                    message=f"Template {template_name} not found",
                    message_color=self.ERROR_COLOR,
                )

            composition: dict[str, list[str]] = template["composition"]  # type: ignore[assignment]
            cost_value = template.get("cost", 150)
            cost = int(cost_value) if isinstance(cost_value, int | str) else 150

            # Validate support limit
            if len(player_faction.companies) >= player_faction.support_limit:
                return CommandResult(
                    success=False,
                    message=f"Support limit reached ({player_faction.support_limit}). "
                    "Cannot recruit more companies.",
                    message_color=self.ERROR_COLOR,
                )

            # Validate gold
            if player_faction.resources["gold"].stockpile < cost:
                return CommandResult(
                    success=False,
                    message=f"Insufficient gold to recruit {template_name} "
                    f"(need {cost}, have {player_faction.resources['gold'].stockpile})",
                    message_color=self.ERROR_COLOR,
                )

            # Load unit configs
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            units_dir = project_root / "data" / "units"
            unit_configs = load_all_units(units_dir)

            # Recruit company
            if self.game_state.map is None:
                return CommandResult(
                    success=False,
                    message="Game map not available",
                    message_color=self.ERROR_COLOR,
                )

            company = recruit_company(
                faction=player_faction,
                settlement=settlement,
                composition=composition,
                unit_configs=unit_configs,
                game_map=self.game_state.map,
                recruitment_cost=cost,
            )

            # Set owner reference
            company.set_owner(player_faction)

            # Log recruit event
            self.game_state.action_log.log_event(
                event_type="recruit",
                actor="Player" if not player_faction.is_ai else "Opponent",
                turn=self.game_state.tick_count,
                details={
                    "company_id": company.id,
                    "settlement_name": settlement.name,
                },
            )

            # Success
            return CommandResult(
                success=True,
                message=f"{template_name} recruited at {settlement.name} "
                f"(position: {company.position})",
                message_color=self.SUCCESS_COLOR,
            )

        except SupportLimitExceededError as e:
            return CommandResult(
                success=False,
                message=str(e),
                message_color=self.ERROR_COLOR,
            )
        except InsufficientResourcesError as e:
            return CommandResult(
                success=False,
                message=str(e),
                message_color=self.ERROR_COLOR,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to recruit company: {e}",
                message_color=self.ERROR_COLOR,
            )

    def move_company_to(
        self,
        company_id: str,
        target_position: tuple[int, int],
    ) -> CommandResult:
        """Move a company to target position.

        Args:
            company_id: ID of company to move
            target_position: Target (x, y) position

        Returns:
            CommandResult with success status and message
        """
        try:
            # Find company
            company = self._find_company(company_id)
            if not company:
                return CommandResult(
                    success=False,
                    message=f"Company {company_id} not found",
                    message_color=self.ERROR_COLOR,
                )

            if self.game_state.map is None:
                return CommandResult(
                    success=False,
                    message="Game map not available",
                    message_color=self.ERROR_COLOR,
                )

            # Capture from_position before move
            from_position = company.position

            # Move company
            move_company(company, target_position, self.game_state.map)

            # Log move event
            self.game_state.action_log.log_event(
                event_type="move",
                actor="Player" if not company.owner.is_ai else "Opponent",
                turn=self.game_state.tick_count,
                details={
                    "company_id": company.id,
                    "from_position": from_position,
                    "to_position": target_position,
                },
            )

            # Success
            return CommandResult(
                success=True,
                message=f"Company {company_id} moved to {target_position}",
                message_color=self.SUCCESS_COLOR,
            )

        except ValueError as e:
            return CommandResult(
                success=False,
                message=str(e),
                message_color=self.ERROR_COLOR,
            )
        except Exception as e:
            return CommandResult(
                success=False,
                message=f"Failed to move company: {e}",
                message_color=self.ERROR_COLOR,
            )

    # ==================== QUERIES ====================
    # Queries return formatted data without modifying state

    def get_faction_stats(self, faction_id: str) -> FactionStats:
        """Get formatted stats for a faction.

        Args:
            faction_id: ID of faction to get stats for

        Returns:
            FactionStats with all display-ready data

        Raises:
            ValueError: If faction not found
        """
        faction = self._find_faction(faction_id)
        if not faction:
            raise ValueError(f"Faction {faction_id} not found")

        return self._formatters.format_faction_stats(faction)

    def get_dual_faction_stats(
        self,
        player_faction_id: str,
        opponent_faction_id: str,
    ) -> tuple[FactionStats, FactionStats]:
        """Get stats for player and opponent.

        Args:
            player_faction_id: Player's faction ID
            opponent_faction_id: Opponent's faction ID

        Returns:
            Tuple of (player_stats, opponent_stats)
        """
        player_stats = self.get_faction_stats(player_faction_id)
        opponent_stats = self.get_faction_stats(opponent_faction_id)
        return (player_stats, opponent_stats)

    def get_logs(
        self,
        turn_number: int | None = None,
        last_n: int | None = None,
    ) -> list[FormattedLogEntry]:
        """Get formatted log entries.

        Args:
            turn_number: Get logs for specific turn (None = all turns)
            last_n: Get last N log entries (None = all)

        Returns:
            List of formatted log entries
        """
        if turn_number is not None:
            events = self.game_state.action_log.get_turn_events(turn_number)
        elif last_n is not None:
            events = self.game_state.action_log.get_recent(last_n)
        else:
            events = self.game_state.action_log.get_all_events()

        return self._formatters.format_log_events(events)

    def get_new_logs(self, since_index: int) -> list[FormattedLogEntry]:
        """Get new log entries since a specific index.

        Args:
            since_index: Index of last processed log entry

        Returns:
            List of new formatted log entries
        """
        all_events = self.game_state.action_log.get_all_events()
        new_events = all_events[since_index:]
        return self._formatters.format_log_events(new_events)

    def get_log_count(self) -> int:
        """Get total number of log entries.

        Returns:
            Total number of log entries
        """
        return len(self.game_state.action_log.get_all_events())

    def get_selection_info(
        self,
        entity_id: str,
        entity_type: Literal["company", "settlement"],
    ) -> CompanyDisplayInfo | SettlementDisplayInfo:
        """Get display info for a selected entity.

        Args:
            entity_id: ID of selected entity
            entity_type: Type of entity ("company" or "settlement")

        Returns:
            Display info for the entity

        Raises:
            ValueError: If entity not found
        """
        if entity_type == "company":
            company = self._find_company(entity_id)
            if not company:
                raise ValueError(f"Company {entity_id} not found")
            return self._formatters.format_company_info(company)
        else:
            settlement = self._find_settlement(entity_id)
            if not settlement:
                raise ValueError(f"Settlement {entity_id} not found")

            # Get player faction ID for ownership check
            player_faction_id = ""
            for faction in self.game_state.factions:
                if not faction.is_ai:
                    player_faction_id = faction.id
                    break

            return self._formatters.format_settlement_info(settlement, player_faction_id)

    def get_available_buildings(self, settlement_id: str) -> list[AvailableBuilding]:
        """Get buildings that can be constructed at settlement.

        Args:
            settlement_id: ID/name of settlement

        Returns:
            List of available buildings with affordability info
        """
        settlement = self._find_settlement(settlement_id)
        if not settlement:
            return []

        try:
            # Load all component configs
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            components_dir = project_root / "data" / "components"
            all_components = load_all_components(components_dir)

            # Filter out already-installed components
            installed_types = {comp.type for comp in settlement.components}
            available = []

            for type_id, config in all_components.items():
                if type_id in installed_types:
                    continue

                # Check affordability
                can_afford = settlement.owner.resources["gold"].stockpile >= config.cost_gold
                error_message = None
                if not can_afford:
                    error_message = f"Need {config.cost_gold} gold"

                available.append(
                    AvailableBuilding(
                        type=config.type,
                        name=config.name,
                        cost_gold=config.cost_gold,
                        production=config.production,
                        can_afford=can_afford,
                        error_message=error_message,
                    )
                )

            return available
        except Exception:
            return []

    def get_available_templates(self) -> list[CompanyTemplate]:
        """Get available company templates.

        Returns:
            List of company templates with costs
        """
        from vibe_game.pygame_ui.hire_company_button import load_company_templates

        templates = load_company_templates()
        result = []

        for template in templates:
            template_name = str(template["name"])
            composition: dict[str, list[str]] = template["composition"]  # type: ignore[assignment]
            cost_value = template.get("cost", 150)
            cost = int(cost_value) if isinstance(cost_value, int | str) else 150
            description = template.get("description", "")

            result.append(
                CompanyTemplate(
                    name=template_name,
                    composition=composition,
                    cost=cost,
                    description=str(description) if description else f"{template_name} company",
                )
            )

        return result

    def get_map_state(self) -> MapState:
        """Get current map state for rendering.

        Returns:
            MapState with tiles, entities, zones
        """
        if self.game_state.map is None:
            return MapState(width=0, height=0, tiles=[], companies=[], settlements=[])

        return MapState(
            width=self.game_state.map.width,
            height=self.game_state.map.height,
            tiles=self.game_state.map.tiles,
            companies=[c for f in self.game_state.factions for c in f.companies],
            settlements=[s for f in self.game_state.factions for s in f.settlements],
        )

    def get_all_factions(self) -> list["Faction"]:
        """Get all factions in the game.

        Returns:
            List of all factions
        """
        return self.game_state.factions

    def get_map_dimensions(self) -> tuple[int, int] | None:
        """Get map width and height.

        Returns:
            Tuple of (width, height) or None if no map
        """
        if self.game_state.map is None:
            return None
        return (self.game_state.map.width, self.game_state.map.height)

    def get_tile(self, x: int, y: int) -> "Tile | None":
        """Get tile at position.

        Args:
            x: X coordinate
            y: Y coordinate

        Returns:
            Tile object or None if invalid position
        """
        if self.game_state.map is None:
            return None
        return self.game_state.map.get_tile(x, y)

    def is_valid_map_position(self, x: int, y: int) -> bool:
        """Check if position is valid on the map.

        Args:
            x: X coordinate
            y: Y coordinate

        Returns:
            True if position is within map bounds
        """
        if self.game_state.map is None:
            return False
        return 0 <= x < self.game_state.map.width and 0 <= y < self.game_state.map.height

    # ==================== HELPERS ====================

    def _find_faction(self, faction_id: str) -> "Faction | None":
        """Find faction by ID.

        Args:
            faction_id: Faction identifier

        Returns:
            Faction object or None if not found
        """
        for faction in self.game_state.factions:
            if faction.id == faction_id:
                return faction
        return None

    def _find_settlement(
        self, settlement_id: str, faction_id: str | None = None
    ) -> "Settlement | None":
        """Find settlement by ID/name, optionally filtered by faction.

        Args:
            settlement_id: Settlement identifier (name or ID)
            faction_id: Optional faction ID to limit search

        Returns:
            Settlement object or None if not found
        """
        for faction in self.game_state.factions:
            # Skip if faction filter specified and doesn't match
            if faction_id is not None and faction.id != faction_id:
                continue

            for settlement in faction.settlements:
                if (
                    settlement.name == settlement_id
                    or getattr(settlement, "id", None) == settlement_id
                ):  # noqa: E501
                    return settlement
        return None

    def _find_company(self, company_id: str) -> "Company | None":
        """Find company by ID.

        Args:
            company_id: Company identifier

        Returns:
            Company object or None if not found
        """
        for faction in self.game_state.factions:
            for company in faction.companies:
                if company.id == company_id:
                    return company
        return None
