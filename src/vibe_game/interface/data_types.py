"""Data types for game interface responses.

These dataclasses define the structure of data returned by GameInterface queries
and commands. They provide a stable, typed API for UIs to consume.
"""

from dataclasses import dataclass


@dataclass
class ResourceInfo:
    """Resource display information."""

    name: str
    stockpile: float
    net_rate: float  # production - consumption
    total_rate: float | None = None  # For gold: net_rate minus shortfall penalty


@dataclass
class UnitInfo:
    """Unit display information."""

    role: str  # "F1", "F2", "S1", etc.
    name: str
    health: int
    max_health: int
    attack: int
    defense: int


@dataclass
class SettlementInfo:
    """Settlement display information."""

    name: str
    position: tuple[int, int]
    level: int
    components: list[str]  # Component names


@dataclass
class CompanyInfo:
    """Company display information."""

    id: str
    position: tuple[int, int]
    total_attack: int
    total_defense: int
    units: list[UnitInfo]


@dataclass
class FactionStats:
    """Complete faction statistics for display."""

    faction_id: str
    faction_name: str
    faction_color: tuple[int, int, int]
    resources: list[ResourceInfo]
    company_count: int
    support_limit: int
    settlements: list[SettlementInfo]
    companies: list[CompanyInfo]


@dataclass
class FormattedLogEntry:
    """A formatted log entry ready for display."""

    message: str
    color: tuple[int, int, int]
    turn_number: int
    event_type: str


@dataclass
class CompanyDisplayInfo:
    """Company information for selection display."""

    company_id: str
    position: tuple[int, int]
    zoc_radius: int
    units: list[UnitInfo]


@dataclass
class SettlementDisplayInfo:
    """Settlement information for selection display."""

    name: str
    owner_name: str
    is_player_owned: bool
    position: tuple[int, int]
    level: int
    zos_radius: int
    zop_radius: int
    components: list[str]
    available_slots: int


@dataclass
class AvailableBuilding:
    """A building that can be constructed."""

    type: str
    name: str
    cost_gold: int
    production: dict[str, int]
    can_afford: bool
    error_message: str | None


@dataclass
class CompanyTemplate:
    """A company template for recruitment."""

    name: str
    composition: dict[str, list[str]]
    cost: int
    description: str


@dataclass
class CommandResult:
    """Result of a command execution."""

    success: bool
    message: str
    message_color: tuple[int, int, int]


@dataclass
class MapState:
    """Current map state."""

    width: int
    height: int
    tiles: list[list]  # 2D array of tiles
    companies: list  # All companies on map
    settlements: list  # All settlements on map
