"""Integration tests for User Story 2: Company Recruitment & Movement.

These tests verify the end-to-end functionality of company recruitment,
composition, movement, and support limits.

These tests use GameInterface to interact with the game state.
"""

from vibe_game.game_loop.game_state import create_test_scenario
from vibe_game.interface.game_interface import GameInterface


class TestUS2AcceptanceScenarios:
    """Integration tests for US2 acceptance criteria."""

    def test_scenario_1_recruit_company_with_full_composition(self):
        """US2 Scenario 1: Settlement with barracks → recruit company → company has slots.

        Acceptance Criteria:
        - Settlement with barracks component provides support capacity
        - Player recruits a company with 6 units
        - Company is created with correct composition
        - All slots filled as specified
        """
        # Setup: Create game with test scenario
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )
        assert result.success, f"Failed to build barracks: {result.message}"

        # Get available templates
        templates = interface.get_available_templates()
        assert len(templates) > 0, "No company templates available"

        # Recruit company using first available template
        template_name = templates[0].name

        result = interface.recruit_company(
            settlement_id=settlement_id,
            template_name=template_name,
        )
        assert result.success, f"Failed to recruit company: {result.message}"

        # Verify company was created through stats
        stats = interface.get_faction_stats(player_faction.id)
        assert stats.company_count > 0

        # Verify resource consumption updated (companies have upkeep)
        assert (
            next(r for r in stats.resources if r.name == "Wood").net_rate < 0
            or next(r for r in stats.resources if r.name == "Iron").net_rate < 0
        )

    def test_scenario_2_move_company_on_map(self):
        """US2 Scenario 2: Company on map → move to empty tile → position updated.

        Acceptance Criteria:
        - Company exists at starting position
        - Target position is valid (in bounds, passable, empty)
        - Company moves to new position
        - Map tile occupancy is updated correctly
        """
        # Setup: Create game and recruit company
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Build barracks and recruit company
        # (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )

        templates = interface.get_available_templates()
        result = interface.recruit_company(
            settlement_id=settlement_id,
            template_name=templates[0].name,
        )
        assert result.success

        # Get company info through interface
        stats = interface.get_faction_stats(player_faction.id)
        company_id = stats.companies[0].id
        initial_company_info = interface.get_selection_info(
            entity_type="company",
            entity_id=company_id,
        )

        initial_position = initial_company_info.position

        # Move company to a new position
        target_position = (30, 30)
        result = interface.move_company_to(
            company_id=company_id,
            target_position=target_position,
        )
        assert result.success, f"Failed to move company: {result.message}"

        # Verify position updated through interface
        updated_company_info = interface.get_selection_info(
            entity_type="company",
            entity_id=company_id,
        )
        assert updated_company_info.position == target_position
        assert updated_company_info.position != initial_position

    def test_scenario_3_support_limit_enforcement(self):
        """US2 Scenario 3: Support limit reached → cannot recruit more companies.

        Acceptance Criteria:
        - Settlement provides support for N companies
        - Player recruits N companies successfully
        - Attempting to recruit N+1 company fails with appropriate error
        """
        # Setup: Create game with limited support
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 10000  # Plenty of gold

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build barracks with limited support (provides 3 support)
        result = interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )
        assert result.success

        # Get support limit
        stats = interface.get_faction_stats(player_faction.id)
        support_limit = stats.support_limit

        templates = interface.get_available_templates()
        template_name = templates[0].name

        # Recruit companies up to support limit
        for i in range(support_limit):
            result = interface.recruit_company(
                settlement_id=settlement_id,
                template_name=template_name,
            )
            assert result.success, f"Failed to recruit company {i + 1}: {result.message}"

        # Verify we hit the limit
        stats_after = interface.get_faction_stats(player_faction.id)
        assert stats_after.company_count == support_limit

        # Try to recruit one more (should fail)
        result = interface.recruit_company(
            settlement_id=settlement_id,
            template_name=template_name,
        )
        assert not result.success, "Should not be able to exceed support limit"
        assert "support limit" in result.message.lower()

    def test_scenario_4_company_composition_details(self):
        """US2 Scenario 4: Company with mixed units → all details visible.

        Acceptance Criteria:
        - Company has unit composition
        - All unit stats are accessible (health, attack, defense, upkeep)
        - Zone of Control radius is calculated correctly
        - Company aggregate stats (total attack, defense, upkeep) calculated correctly
        """
        # Setup: Create game and recruit company
        game_state = create_test_scenario(seed=42)
        interface = GameInterface(game_state)

        # Set up gold (still need direct access for test setup)
        player_faction = game_state.factions[0]
        player_faction.resources["gold"].stockpile = 2000

        # Get settlement (need direct access since SettlementInfo doesn't have id)
        settlement_id = player_faction.settlements[0].id

        # Build barracks
        interface.build_component(
            settlement_id=settlement_id,
            component_type="barracks",
        )

        # Recruit company
        templates = interface.get_available_templates()
        result = interface.recruit_company(
            settlement_id=settlement_id,
            template_name=templates[0].name,
        )
        assert result.success

        # Get detailed company info through interface
        stats = interface.get_faction_stats(player_faction.id)
        company_id = stats.companies[0].id
        company_info = interface.get_selection_info(
            entity_type="company",
            entity_id=company_id,
        )

        # Verify all details accessible
        assert len(company_info.units) > 0, "Company should have units"

        # Verify unit details
        for unit in company_info.units:
            assert unit.name == "Swordsman"
            assert unit.max_health > 0
            assert unit.health > 0
            assert unit.attack >= 0
            assert unit.defense >= 0

        # Verify ZoC radius exists
        assert company_info.zoc_radius > 0
