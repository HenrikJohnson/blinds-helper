"""Config flow for the Blinds Helper integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.cover import DOMAIN as COVER_DOMAIN
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    CONF_INVERT_DIRECTION,
    CONF_INVERT_OPEN_CLOSED,
    CONF_INVERT_POSITION,
    CONF_INVERT_SET_POSITION,
    CONF_OPEN_CLOSE_MODE,
    CONF_SOURCE_ENTITY,
    DOMAIN,
    OPEN_CLOSE_MODES,
    resolve_open_close_mode,
)

INVERSION_OPTIONS = (
    CONF_INVERT_OPEN_CLOSED,
    CONF_INVERT_POSITION,
    CONF_INVERT_SET_POSITION,
    CONF_INVERT_DIRECTION,
)


def _options_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the schema for the inversion options."""
    booleans = {
        option: vol.Required(option, default=defaults.get(option, False))
        for option in INVERSION_OPTIONS
    }
    return vol.Schema(
        {
            booleans[CONF_INVERT_OPEN_CLOSED]: BooleanSelector(),
            vol.Required(
                CONF_OPEN_CLOSE_MODE, default=resolve_open_close_mode(defaults)
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(OPEN_CLOSE_MODES),
                    translation_key="open_close_mode",
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            booleans[CONF_INVERT_POSITION]: BooleanSelector(),
            booleans[CONF_INVERT_SET_POSITION]: BooleanSelector(),
            booleans[CONF_INVERT_DIRECTION]: BooleanSelector(),
        }
    )


class BlindsHelperConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Blinds Helper."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        """Return the options flow for this handler."""
        return BlindsHelperOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {
                        vol.Required(CONF_NAME): TextSelector(),
                        vol.Required(CONF_SOURCE_ENTITY): EntitySelector(
                            EntitySelectorConfig(domain=COVER_DOMAIN)
                        ),
                        **_options_schema({}).schema,
                    }
                ),
            )

        name = user_input.pop(CONF_NAME)
        source_entity = user_input.pop(CONF_SOURCE_ENTITY)

        return self.async_create_entry(
            title=name,
            data={CONF_SOURCE_ENTITY: source_entity},
            options=user_input,
        )


class BlindsHelperOptionsFlow(OptionsFlow):
    """Handle options for Blinds Helper."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the inversion options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(self.config_entry.options),
        )
