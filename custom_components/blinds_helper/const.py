"""Constants for the Blinds Helper integration."""

from typing import Final

DOMAIN: Final = "blinds_helper"

CONF_SOURCE_ENTITY: Final = "source_entity"

CONF_INVERT_OPEN_CLOSED: Final = "invert_open_closed"
CONF_OPEN_CLOSE_MODE: Final = "open_close_mode"
# Legacy option from before open/close mode became a select; kept for migration.
CONF_INVERT_COMMANDS: Final = "invert_commands"

MODE_NORMAL: Final = "normal"
MODE_REVERSED: Final = "reversed"
MODE_SET_POSITION: Final = "set_position"
OPEN_CLOSE_MODES: Final = (MODE_NORMAL, MODE_REVERSED, MODE_SET_POSITION)


def resolve_open_close_mode(options: dict) -> str:
    """Return the open/close mode, migrating the legacy invert_commands toggle."""
    mode = options.get(CONF_OPEN_CLOSE_MODE)
    if mode is None:
        mode = MODE_REVERSED if options.get(CONF_INVERT_COMMANDS) else MODE_NORMAL
    return mode if mode in OPEN_CLOSE_MODES else MODE_NORMAL
CONF_INVERT_POSITION: Final = "invert_position"
CONF_INVERT_SET_POSITION: Final = "invert_set_position"
CONF_INVERT_DIRECTION: Final = "invert_direction"
