"""Internal formatting helpers for GameInterface.

Converts game model objects into display-ready dataclass structures.
"""

from typing import TYPE_CHECKING

from vibe_game.interface.data_types import (
    CompanyDisplayInfo,
    CompanyInfo,
    FactionStats,
    FormattedLogEntry,
    ResourceInfo,
    SettlementDisplayInfo,
    SettlementInfo,
    UnitInfo,
)

if TYPE_CHECKING:
    from vibe_game.economy.resources import Faction
    from vibe_game.game_loop.action_log import LogEvent
    from vibe_game.settlements.settlement import Settlement
    from vibe_game.units.company import Company


class Formatters:
    """Internal formatting methods used by GameInterface."""

    # Color constants for log formatting
    PLAYER_COLOR = (255, 255, 255)  # White
    OPPONENT_COLOR = (150, 200, 255)  # Light cyan
    COMBAT_COLOR = (255, 255, 150)  # Yellow
    TURN_END_COLOR = (180, 180, 180)  # Light gray

    def format_faction_stats(self, faction: "Faction") -> FactionStats:
        """Format faction data into FactionStats.

        Args:
            faction: Faction to format

        Returns:
            FactionStats object with all display-ready data
        """
        # Extract resources
        resources = self._extract_resources(faction)

        # Extract settlements
        settlements = self._extract_settlements(faction)

        # Extract companies
        companies = self._extract_companies(faction)

        return FactionStats(
            faction_id=faction.id,
            faction_name=faction.name,
            faction_color=self._get_faction_color(faction.id),
            resources=resources,
            company_count=len(faction.companies),
            support_limit=faction.support_limit,
            settlements=settlements,
            companies=companies,
        )

    def _extract_resources(self, faction: "Faction") -> list[ResourceInfo]:
        """Extract resource information from faction.

        Args:
            faction: Faction to extract resources from

        Returns:
            List of ResourceInfo objects
        """
        from vibe_game.economy.production import calculate_resource_shortfall

        resource_order = ["gold", "wood", "stone", "iron", "mana"]
        resources = []

        # Calculate shortfall penalty for gold
        shortfall = calculate_resource_shortfall(faction)
        shortfall_penalty = sum(shortfall.values())

        for resource_type in resource_order:
            resource = faction.resources.get(resource_type)
            if resource:
                net_rate = resource.production_rate - resource.consumption_rate

                # For gold, include total rate with shortfall penalty
                if resource_type == "gold":
                    total_rate = net_rate - shortfall_penalty
                    resources.append(
                        ResourceInfo(
                            name=resource_type.capitalize(),
                            stockpile=resource.stockpile,
                            net_rate=net_rate,
                            total_rate=total_rate,
                        )
                    )
                else:
                    resources.append(
                        ResourceInfo(
                            name=resource_type.capitalize(),
                            stockpile=resource.stockpile,
                            net_rate=net_rate,
                        )
                    )

        return resources

    def _extract_settlements(self, faction: "Faction") -> list[SettlementInfo]:
        """Extract settlement information from faction.

        Args:
            faction: Faction to extract settlements from

        Returns:
            List of SettlementInfo objects
        """
        settlements = []

        for settlement in faction.settlements:
            component_names = [comp.name for comp in settlement.components]
            settlements.append(
                SettlementInfo(
                    name=settlement.name,
                    position=settlement.position,
                    level=settlement.upgrade_level,
                    components=component_names,
                )
            )

        return settlements

    def _extract_companies(self, faction: "Faction") -> list[CompanyInfo]:
        """Extract company information from faction.

        Args:
            faction: Faction to extract companies from

        Returns:
            List of CompanyInfo objects
        """
        companies = []

        for company in faction.companies:
            # Extract unit information
            units = self._extract_units(company)

            companies.append(
                CompanyInfo(
                    id=company.id,
                    position=company.position,
                    total_attack=company.get_total_attack(),
                    total_defense=company.get_total_defense(),
                    units=units,
                )
            )

        return companies

    def _extract_units(self, company: "Company") -> list[UnitInfo]:
        """Extract unit information from company.

        Args:
            company: Company to extract units from

        Returns:
            List of UnitInfo objects
        """
        units = []

        # All units
        for i, unit in enumerate(company.units, 1):
            units.append(
                UnitInfo(
                    role=f"U{i}",
                    name=unit.name,
                    health=unit.health,
                    max_health=unit.max_health,
                    attack=unit.attack,
                    defense=unit.defense,
                )
            )

        return units

    def _get_faction_color(self, faction_id: str) -> tuple[int, int, int]:
        """Get faction-specific color for display.

        Args:
            faction_id: Faction identifier

        Returns:
            RGB color tuple for faction
        """
        # Player factions (non-AI) get blue, AI factions get red
        if faction_id.startswith("player"):
            return (100, 149, 237)  # Light blue
        elif faction_id.startswith("ai"):
            return (255, 69, 0)  # Red-orange
        else:
            return (255, 255, 255)  # White fallback

    def format_log_events(self, events: list["LogEvent"]) -> list[FormattedLogEntry]:
        """Format log events into display entries.

        Args:
            events: Events to format

        Returns:
            List of formatted log entries
        """
        formatted_entries = []

        for event in events:
            entries = self._format_single_event(event)
            formatted_entries.extend(entries)

        return formatted_entries

    def _format_single_event(self, event: "LogEvent") -> list[FormattedLogEntry]:
        """Format a single event into one or more log entries.

        Args:
            event: Event to format

        Returns:
            List of formatted log entries (some events produce multiple lines)
        """
        turn = event.turn_number
        actor = event.actor
        details = event.details

        # Determine base color based on event type and actor
        if event.type in ("combat_initiated", "combat_progress", "combat_concluded"):
            base_color = self.COMBAT_COLOR
        elif actor == "Player":
            base_color = self.PLAYER_COLOR
        else:  # Opponent
            base_color = self.OPPONENT_COLOR

        messages: list[FormattedLogEntry] = []

        # Format based on event type
        if event.type == "recruit":
            company_id = details.get("company_id", "unknown")
            settlement_name = details.get("settlement_name", "unknown")
            msg = f"T{turn}: [{actor}] recruited company {company_id} at {settlement_name}"
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

        elif event.type == "build":
            component_type = details.get("component_type", "unknown")
            settlement_name = details.get("settlement_name", "unknown")
            msg = f"T{turn}: [{actor}] built {component_type} at {settlement_name}"
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

        elif event.type == "upgrade":
            settlement_name = details.get("settlement_name", "unknown")
            new_level = details.get("new_level", "?")
            new_slots = details.get("new_slots", "?")
            msg = (
                f"T{turn}: [{actor}] upgraded {settlement_name} "
                f"to level {new_level} ({new_slots} slots)"
            )
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

        elif event.type == "move":
            company_id = details.get("company_id", "unknown")
            from_pos = details.get("from_position", (0, 0))
            to_pos = details.get("to_position", (0, 0))
            msg = f"T{turn}: [{actor}] moved company {company_id} from {from_pos} to {to_pos}"
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

        elif event.type == "combat_initiated":
            attacker_id = details.get("attacker_company_id", "unknown")
            defender_id = details.get("defender_company_id", "unknown")
            attacker_units = details.get("attacker_units", 0)
            defender_units = details.get("defender_units", 0)
            msg = (
                f"T{turn}: [{actor}] Combat started! {attacker_id} ({attacker_units} units) "
                f"vs {defender_id} ({defender_units} units)"
            )
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

        elif event.type == "combat_progress":
            round_num = details.get("round_number", 0)
            damage_to_attacker = details.get("damage_to_attacker", 0)
            damage_to_defender = details.get("damage_to_defender", 0)
            attacker_casualties = details.get("attacker_casualties", 0)
            defender_casualties = details.get("defender_casualties", 0)

            # Round summary
            msg = (
                f"T{turn}:   Round {round_num}: Attacker dealt {damage_to_defender} damage, "
                f"Defender dealt {damage_to_attacker} damage"
            )
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

            # Casualties (if any)
            if attacker_casualties > 0 or defender_casualties > 0:
                msg = (
                    f"T{turn}:     Casualties: Attacker: {attacker_casualties}, "
                    f"Defender: {defender_casualties}"
                )
                messages.append(
                    FormattedLogEntry(
                        message=msg, color=base_color, turn_number=turn, event_type=event.type
                    )
                )

        elif event.type == "combat_concluded":
            outcome = details.get("outcome", "unknown")
            rounds = details.get("rounds", 0)
            victor = details.get("victor")
            attacker_casualties = details.get("attacker_casualties", 0)
            defender_casualties = details.get("defender_casualties", 0)
            attacker_initial = details.get("attacker_initial_units", 0)
            defender_initial = details.get("defender_initial_units", 0)
            settlement_captured = details.get("settlement_captured")

            # Combat end summary
            msg = f"T{turn}: Combat ended after {rounds} rounds: {outcome}"
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

            # Victor and casualties
            victor_str = victor if victor else "none"
            msg = (
                f"T{turn}:   Victor: {victor_str} | Casualties: "
                f"Attacker: {attacker_casualties}/{attacker_initial}, "
                f"Defender: {defender_casualties}/{defender_initial}"
            )
            messages.append(
                FormattedLogEntry(
                    message=msg, color=base_color, turn_number=turn, event_type=event.type
                )
            )

            # Settlement captured (if any)
            if settlement_captured:
                msg = f"T{turn}:   Settlement {settlement_captured} captured!"
                messages.append(
                    FormattedLogEntry(
                        message=msg, color=base_color, turn_number=turn, event_type=event.type
                    )
                )

        elif event.type == "turn_end":
            # Turn end message
            msg = f"T{turn}: Turn {turn} completed"
            messages.append(
                FormattedLogEntry(
                    message=msg,
                    color=self.TURN_END_COLOR,
                    turn_number=turn,
                    event_type=event.type,
                )
            )
            # Add separator
            msg = "========================================"
            messages.append(
                FormattedLogEntry(
                    message=msg,
                    color=self.TURN_END_COLOR,
                    turn_number=turn,
                    event_type=event.type,
                )
            )

        return messages

    def format_company_info(self, company: "Company") -> CompanyDisplayInfo:
        """Format company data into display info.

        Args:
            company: Company to format

        Returns:
            CompanyDisplayInfo object
        """
        units = self._extract_units(company)

        return CompanyDisplayInfo(
            company_id=company.id,
            position=company.position,
            zoc_radius=company.zone_of_control_radius,
            units=units,
        )

    def format_settlement_info(
        self, settlement: "Settlement", player_faction_id: str
    ) -> SettlementDisplayInfo:
        """Format settlement data into display info.

        Args:
            settlement: Settlement to format
            player_faction_id: Player's faction ID for ownership check

        Returns:
            SettlementDisplayInfo object
        """
        return SettlementDisplayInfo(
            name=settlement.name,
            owner_name=settlement.owner.name,
            is_player_owned=(settlement.owner.id == player_faction_id),
            position=settlement.position,
            level=settlement.upgrade_level,
            zos_radius=settlement.zone_of_supply_radius,
            zop_radius=settlement.zone_of_population_radius,
            components=[comp.name for comp in settlement.components],
            available_slots=settlement.component_slots - len(settlement.components),
        )
