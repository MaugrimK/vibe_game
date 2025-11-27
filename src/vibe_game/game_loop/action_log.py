"""Action log data structures for tracking game events.

This module provides data structures for recording and retrieving game events
such as recruitment, building, movement, and combat actions.
"""

import time
from dataclasses import dataclass
from typing import Any, Literal

EventType = Literal[
    "recruit",
    "build",
    "upgrade",  # Settlement upgrade event
    "move",
    "combat",  # Deprecated but kept for backward compatibility
    "combat_initiated",  # NEW: Combat start event
    "combat_progress",  # NEW: Round summary event
    "combat_concluded",  # NEW: Combat end event
    "turn_end",
]
ActorType = Literal["Player", "Opponent"]


@dataclass
class LogEvent:
    """Represents a single recorded game action.

    Attributes:
        type: Event category (recruit, build, move, combat, turn_end)
        actor: Who performed the action ("Player" or "Opponent")
        turn_number: Turn when event occurred
        details: Event-specific data (entity IDs, positions, outcomes)
        timestamp: System timestamp for sorting events within same turn
    """

    type: EventType
    actor: ActorType
    turn_number: int
    details: dict[str, Any]
    timestamp: float


class ActionLog:
    """Central data structure maintaining chronological history of game events.

    The action log maintains an ordered list of events with automatic trimming
    to prevent unbounded memory growth.
    """

    def __init__(self, max_events: int = 1000):
        """Initialize action log.

        Args:
            max_events: Maximum number of events to retain (oldest discarded first)
        """
        self.events: list[LogEvent] = []
        self.max_events = max_events

    def log_event(
        self,
        event_type: EventType,
        actor: ActorType,
        turn: int,
        details: dict[str, Any],
    ) -> None:
        """Add a new event to the log.

        Args:
            event_type: Type of event (recruit, build, move, combat, turn_end)
            actor: Who performed the action ("Player" or "Opponent")
            turn: Turn number when event occurred
            details: Event-specific data
        """
        event = LogEvent(
            type=event_type,
            actor=actor,
            turn_number=turn,
            details=details,
            timestamp=time.time(),
        )
        self.events.append(event)

        # Trim oldest events if we exceed max_events
        if len(self.events) > self.max_events:
            self.events = self.events[-self.max_events :]

    def get_recent(self, count: int) -> list[LogEvent]:
        """Get the most recent N events in reverse chronological order.

        Args:
            count: Number of recent events to retrieve

        Returns:
            List of events, most recent first
        """
        return list(reversed(self.events[-count:]))

    def get_turn_events(self, turn: int) -> list[LogEvent]:
        """Get all events from a specific turn.

        Args:
            turn: Turn number to filter by

        Returns:
            List of events from the specified turn, in chronological order
        """
        return [event for event in self.events if event.turn_number == turn]

    def get_all_events(self) -> list[LogEvent]:
        """Get all events in chronological order.

        Returns:
            Complete list of events, oldest first
        """
        return self.events.copy()
