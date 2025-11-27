"""Unified game interface package.

Provides a single API layer for all game interactions, decoupling
UI implementations from game model logic.
"""

from vibe_game.interface.data_types import (
    AvailableBuilding,
    CommandResult,
    CompanyDisplayInfo,
    CompanyInfo,
    CompanyTemplate,
    FactionStats,
    FormattedLogEntry,
    MapState,
    ResourceInfo,
    SettlementDisplayInfo,
    SettlementInfo,
    UnitInfo,
)
from vibe_game.interface.game_interface import GameInterface

__all__ = [
    "GameInterface",
    "CommandResult",
    "FactionStats",
    "ResourceInfo",
    "SettlementInfo",
    "CompanyInfo",
    "UnitInfo",
    "FormattedLogEntry",
    "CompanyDisplayInfo",
    "SettlementDisplayInfo",
    "AvailableBuilding",
    "CompanyTemplate",
    "MapState",
]
