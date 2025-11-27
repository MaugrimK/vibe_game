"""AI opponent decision-making and action execution (US6).

This module implements the AI player's decision-making system using
simple heuristics to manage economy, expansion, military, and combat.

AI interacts with the game through GameInterface (same as UI) to ensure
consistent validation and execution logic.
"""

import math
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vibe_game.economy.resources import Faction
    from vibe_game.game_loop.game_state import GameState
    from vibe_game.interface.game_interface import GameInterface


@dataclass
class AIConfig:
    """AI configuration loaded from game_rules.yaml."""

    economy_boost_threshold: int
    expansion_gold_threshold: int
    expansion_safety_radius: float
    military_buffer: int
    attack_strength_ratio: float

    @classmethod
    def load(cls) -> "AIConfig":
        """Load AI configuration from game_rules.yaml."""
        from vibe_game.config.loader import load_game_rules

        rules_file = Path("data/game_rules.yaml")
        game_rules = load_game_rules(rules_file)
        return cls(
            economy_boost_threshold=game_rules.ai.economy_boost_threshold,
            expansion_gold_threshold=game_rules.ai.expansion_gold_threshold,
            expansion_safety_radius=game_rules.ai.expansion_safety_radius,
            military_buffer=game_rules.ai.military_buffer,
            attack_strength_ratio=game_rules.ai.attack_strength_ratio,
        )


# Global config instance (loaded once)
_ai_config: AIConfig | None = None


def get_ai_config() -> AIConfig:
    """Get AI configuration (loads from YAML if not already loaded)."""
    global _ai_config
    if _ai_config is None:
        _ai_config = AIConfig.load()
    return _ai_config


def needs_economy_boost(faction: "Faction") -> bool:
    """Check if faction needs to prioritize economy.

    Args:
        faction: The faction to evaluate

    Returns:
        True if gold is below economy threshold
    """
    config = get_ai_config()
    return faction.resources["gold"].stockpile < config.economy_boost_threshold


def should_expand(faction: "Faction", game_state: "GameState") -> bool:
    """Check if faction should build a new settlement.

    Args:
        faction: The faction to evaluate
        game_state: Current game state

    Returns:
        True if expansion is favorable (sufficient gold, no nearby enemies)
    """
    config = get_ai_config()

    # Check gold threshold
    if faction.resources["gold"].stockpile < config.expansion_gold_threshold:
        return False

    # Check for nearby enemy companies
    for settlement in faction.settlements:
        for enemy_faction in game_state.factions:
            if enemy_faction.id == faction.id:
                continue

            for enemy_company in enemy_faction.companies:
                distance = math.sqrt(
                    (settlement.position[0] - enemy_company.position[0]) ** 2
                    + (settlement.position[1] - enemy_company.position[1]) ** 2
                )
                if distance < config.expansion_safety_radius:
                    return False

    return True


def needs_military(faction: "Faction", game_state: "GameState") -> bool:
    """Check if faction needs more military units.

    Args:
        faction: The faction to evaluate
        game_state: Current game state

    Returns:
        True if company count is below enemy count + buffer
    """
    config = get_ai_config()
    ai_company_count = len(faction.companies)
    enemy_company_count = sum(len(f.companies) for f in game_state.factions if f.id != faction.id)

    return ai_company_count < (enemy_company_count + config.military_buffer)


def make_ai_decision(
    faction: "Faction", game_state: "GameState", game_interface: "GameInterface"
) -> bool:
    """Main AI decision-making function.

    Evaluates faction state and executes highest priority action using GameInterface.

    Priority order:
    1. Economy (if gold below threshold)
    2. Military (if outnumbered)
    3. Expansion (if resources available and safe)
    4. None (if no action needed)

    Args:
        faction: The AI faction making the decision
        game_state: Current game state
        game_interface: Game interface for executing actions

    Returns:
        True if action was taken, False otherwise
    """
    # Priority 1: Economy boost if low on gold
    if needs_economy_boost(faction):
        # Find settlement with available slots and no market
        for settlement in faction.settlements:
            if len(settlement.components) < settlement.component_slots:
                # Check if settlement already has a market
                has_market = any(comp.type == "market" for comp in settlement.components)
                if not has_market:
                    # Try to build market (use settlement name which is unique)
                    result = game_interface.build_component(
                        settlement_id=settlement.name, component_type="market"
                    )
                    return result.success

    # Priority 2: Military if outnumbered
    if needs_military(faction, game_state):
        # Get available templates
        templates = game_interface.get_available_templates()
        if templates:
            # Use first available template
            template = templates[0]

            # Find settlement with support capacity
            for settlement in faction.settlements:
                # Check if we have enough support capacity
                if len(faction.companies) < faction.support_limit:
                    # Check if we have enough gold
                    if faction.resources["gold"].stockpile >= template.cost:
                        # Try to recruit company (use settlement name which is unique)
                        result = game_interface.recruit_company(
                            settlement_id=settlement.name,
                            template_name=template.name,
                        )
                        if result.success:
                            return True
                else:
                    # Need to build barracks first
                    if len(settlement.components) < settlement.component_slots:
                        has_barracks = any(
                            comp.type == "barracks" for comp in settlement.components
                        )
                        if not has_barracks:
                            result = game_interface.build_component(
                                settlement_id=settlement.name,
                                component_type="barracks",
                            )
                            if result.success:
                                return True

    # Priority 3: Expansion if favorable
    if should_expand(faction, game_state):
        # TODO: Add build_settlement to GameInterface
        # For now, we skip expansion until the interface method is added
        pass

    # No action taken
    return False
