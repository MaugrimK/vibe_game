"""Logs panel for displaying game messages and errors.

Displays game messages, errors, and events at bottom-right (900x550).
"""

from typing import TYPE_CHECKING, Any

import pygame

if TYPE_CHECKING:
    from vibe_game.game_loop.action_log import ActionLog, LogEvent


class LogsPanel:
    """Displays game messages, errors, and events.

    Attributes:
        position: (x, y) position of panel
        size: (width, height) size of panel
        messages: List of (message, color) tuples
        font: Font for rendering text
        text_color: Default text color
        max_messages: Maximum number of messages to display
        background_color: Panel background color
        border_color: Panel border color
        last_event_index: Index of last processed event from action log
    """

    BACKGROUND_COLOR = (40, 40, 40)  # Dark gray
    BORDER_COLOR = (255, 255, 255)  # White
    TEXT_COLOR = (255, 255, 255)  # White
    ERROR_COLOR = (255, 100, 100)  # Light red
    PLAYER_COLOR = (255, 255, 255)  # White
    OPPONENT_COLOR = (150, 200, 255)  # Light cyan
    COMBAT_COLOR = (255, 255, 150)  # Yellow
    TURN_END_COLOR = (180, 180, 180)  # Light gray

    def __init__(
        self,
        position: tuple[int, int],
        size: tuple[int, int],
        max_messages: int = 20,
        font_size: int = 18,
    ):
        """Initialize logs panel.

        Args:
            position: (x, y) position of panel
            size: (width, height) size of panel
            max_messages: Maximum number of messages to store (default: 20)
            font_size: Font size for messages (default: 18)
        """
        self.position = position
        self.size = size
        self.messages: list[tuple[str, tuple[int, int, int]]] = []
        self.max_messages = max_messages
        self.background_color = self.BACKGROUND_COLOR
        self.border_color = self.BORDER_COLOR
        self.text_color = self.TEXT_COLOR
        self.last_event_index = 0  # Track last processed event

        # Initialize font
        self.font = pygame.font.Font(None, font_size)

    def add_message(self, message: str, color: tuple[int, int, int] | None = None) -> None:
        """Add a message to the logs panel.

        Args:
            message: Message text
            color: Text color (default: white)
        """
        if color is None:
            color = self.text_color

        self.messages.append((message, color))

        # Trim to max_messages
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages :]

    def add_error(self, message: str) -> None:
        """Add an error message to the logs panel.

        Args:
            message: Error message text
        """
        self.add_message(f"ERROR: {message}", self.ERROR_COLOR)

    def render(self, screen: pygame.Surface) -> None:
        """Render logs panel to screen.

        Args:
            screen: Pygame surface to render to
        """
        # Draw panel background
        panel_rect = pygame.Rect(self.position[0], self.position[1], self.size[0], self.size[1])
        pygame.draw.rect(screen, self.background_color, panel_rect)

        # Draw panel border
        pygame.draw.rect(screen, self.border_color, panel_rect, 1)

        # Render messages (from bottom to top, newest at bottom)
        line_height = self.font.get_height() + 2  # 2px spacing between lines
        y_offset = self.position[1] + self.size[1] - line_height - 5  # Start from bottom

        # Render messages in reverse order (newest at bottom)
        for message, color in reversed(self.messages):
            if y_offset < self.position[1] + 5:  # Stop if we reach the top
                break

            # Render message text
            text_surface = self.font.render(message, True, color)
            screen.blit(text_surface, (self.position[0] + 5, y_offset))

            y_offset -= line_height

    def clear(self) -> None:
        """Clear all messages from the logs panel."""
        self.messages.clear()

    def sync_from_action_log(self, action_log: "ActionLog") -> None:
        """Sync new events from the action log.

        Processes new events from the action log and adds them to the panel
        with appropriate formatting and colors.

        Args:
            action_log: The action log to sync from
        """
        all_events = action_log.get_all_events()

        # Process only new events
        for i in range(self.last_event_index, len(all_events)):
            event = all_events[i]
            self._add_event(event)

        # Update last event index
        self.last_event_index = len(all_events)

    def _add_event(self, event: "LogEvent") -> None:
        """Add a formatted event to the logs panel.

        Args:
            event: The log event to format and add
        """
        # Format the event based on type
        messages = self._format_event(event)

        # Add all formatted messages
        for message, color in messages:
            self.add_message(message, color)

    def _format_event(self, event: "LogEvent") -> list[tuple[str, tuple[int, int, int]]]:
        """Format an event into displayable messages.

        Args:
            event: The log event to format

        Returns:
            List of (message, color) tuples
        """
        turn = event.turn_number
        actor = event.actor
        details = event.details

        # Determine base color based on actor
        if event.type in ("combat_initiated", "combat_progress", "combat_concluded"):
            base_color = self.COMBAT_COLOR
        elif actor == "Player":
            base_color = self.PLAYER_COLOR
        else:  # Opponent
            base_color = self.OPPONENT_COLOR

        messages: list[tuple[str, tuple[int, int, int]]] = []

        # Format based on event type
        if event.type == "recruit":
            company_id = details.get("company_id", "unknown")
            settlement_name = details.get("settlement_name", "unknown")
            msg = f"T{turn}: [{actor}] recruited company {company_id} at {settlement_name}"
            messages.append((msg, base_color))

        elif event.type == "build":
            component_type = details.get("component_type", "unknown")
            settlement_name = details.get("settlement_name", "unknown")
            msg = f"T{turn}: [{actor}] built {component_type} at {settlement_name}"
            messages.append((msg, base_color))

        elif event.type == "upgrade":
            settlement_name = details.get("settlement_name", "unknown")
            new_level = details.get("new_level", "?")
            new_slots = details.get("new_slots", "?")
            msg = (
                f"T{turn}: [{actor}] upgraded {settlement_name} "
                f"to level {new_level} ({new_slots} slots)"
            )
            messages.append((msg, base_color))

        elif event.type == "move":
            company_id = details.get("company_id", "unknown")
            from_pos = details.get("from_position", (0, 0))
            to_pos = details.get("to_position", (0, 0))
            msg = f"T{turn}: [{actor}] moved company {company_id} from {from_pos} to {to_pos}"
            messages.append((msg, base_color))

        elif event.type == "combat_initiated":
            attacker_id = details.get("attacker_company_id", "unknown")
            defender_id = details.get("defender_company_id", "unknown")
            attacker_units = details.get("attacker_units", 0)
            defender_units = details.get("defender_units", 0)
            msg = (
                f"T{turn}: [{actor}] Combat started! {attacker_id} ({attacker_units} units) "
                f"vs {defender_id} ({defender_units} units)"
            )
            messages.append((msg, base_color))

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
            messages.append((msg, base_color))

            # Casualties (if any)
            if attacker_casualties > 0 or defender_casualties > 0:
                msg = (
                    f"T{turn}:     Casualties: Attacker: {attacker_casualties}, "
                    f"Defender: {defender_casualties}"
                )
                messages.append((msg, base_color))

            # Morale threshold (if crossed)
            morale_threshold: dict[str, Any] | None = details.get("morale_threshold_crossed")
            if morale_threshold:
                company = morale_threshold.get("company", "unknown")
                threshold = morale_threshold.get("threshold", 0)
                new_value = morale_threshold.get("new_value", 0)
                msg = f"T{turn}:     {company} morale dropped below {threshold}% (now {new_value})"
                messages.append((msg, base_color))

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
            messages.append((msg, base_color))

            # Victor and casualties
            victor_str = victor if victor else "none"
            msg = (
                f"T{turn}:   Victor: {victor_str} | Casualties: "
                f"Attacker: {attacker_casualties}/{attacker_initial}, "
                f"Defender: {defender_casualties}/{defender_initial}"
            )
            messages.append((msg, base_color))

            # Settlement captured (if any)
            if settlement_captured:
                msg = f"T{turn}:   Settlement {settlement_captured} captured!"
                messages.append((msg, base_color))

        elif event.type == "turn_end":
            # Add separator
            msg = "========================================"
            messages.append((msg, self.TURN_END_COLOR))

        return messages
