"""Main entry point for the Vibe Game game.

This module provides the entry point when running the package as a script:
    python -m vibe_game

It initializes the game state with a test scenario and launches the pygame interface.
"""

from vibe_game.game_loop.game_state import create_test_scenario
from vibe_game.pygame_ui.interface import PygameInterface


def main() -> None:
    """Initialize the game and launch the pygame interface."""
    # Initialize game with test scenario
    # This creates a playable environment with:
    # - A 50x50 map with terrain from default_map.yaml
    # - Player and AI factions with starting resources
    # - Starting settlements and companies for both sides
    game_state = create_test_scenario()

    # Create and run pygame interface with dimetric projection
    pygame_interface = PygameInterface(game_state, tile_size=32, screen_size="small_screen")

    print("Launching Vibe Game with dimetric projection...")

    try:
        pygame_interface.run()
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        print("\n\nGame interrupted. Goodbye!")
    except Exception as e:
        # Handle any other errors
        print(f"\n\nAn error occurred: {e}")
        raise


if __name__ == "__main__":
    main()
