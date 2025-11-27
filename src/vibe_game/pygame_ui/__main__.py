"""Entry point for the pygame-CE graphical interface.

Run with: python -m vibe_game.pygame_ui [--screen-size SIZE]

This launches the pygame-CE graphical interface using the same test scenario
as the CLI game, ensuring consistency between interfaces.

Examples:
    python -m vibe_game.pygame_ui  # Default: dimetric projection and small screen
    python -m vibe_game.pygame_ui --screen-size large_screen  # Use larger window
"""

import click

from vibe_game.game_loop.game_state import create_test_scenario
from vibe_game.pygame_ui.interface import PygameInterface


@click.command()
@click.option(
    "--screen-size",
    type=click.Choice(["small_screen", "large_screen"], case_sensitive=False),
    default="small_screen",
    help="Screen size: small_screen (1400x900) or large_screen (2100x1350, 1.5x larger).",
)
def main(screen_size: str) -> None:
    """Initialize the game and launch the pygame interface.

    Args:
        screen_size: Screen size mode ("small_screen" or "large_screen")
    """
    # Initialize game with test scenario (same as CLI)
    # This creates a playable environment with:
    # - A 50x50 map with terrain from default_map.yaml
    # - Player and AI factions with starting resources
    # - Starting settlements and companies for both sides
    game_state = create_test_scenario()

    # Create and run pygame interface with dimetric projection and selected screen size
    pygame_interface = PygameInterface(game_state, tile_size=32, screen_size=screen_size)

    print(f"Launching Vibe Game with dimetric projection and {screen_size} size...")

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
