"""Cover platform for the Blinds Helper integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    ATTR_TILT_POSITION,
    DOMAIN as COVER_DOMAIN,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_SUPPORTED_FEATURES,
    SERVICE_CLOSE_COVER,
    SERVICE_CLOSE_COVER_TILT,
    SERVICE_OPEN_COVER,
    SERVICE_OPEN_COVER_TILT,
    SERVICE_SET_COVER_POSITION,
    SERVICE_SET_COVER_TILT_POSITION,
    SERVICE_STOP_COVER,
    SERVICE_STOP_COVER_TILT,
    STATE_CLOSED,
    STATE_CLOSING,
    STATE_OPEN,
    STATE_OPENING,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    CONF_INVERT_DIRECTION,
    CONF_INVERT_OPEN_CLOSED,
    CONF_INVERT_POSITION,
    CONF_INVERT_SET_POSITION,
    CONF_SOURCE_ENTITY,
    MODE_REVERSED,
    MODE_SET_POSITION,
    resolve_open_close_mode,
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Blinds Helper cover entity."""
    async_add_entities([BlindsHelperCover(hass, config_entry)])


class BlindsHelperCover(CoverEntity):
    """A cover that wraps another cover and remaps its reported state."""

    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize the wrapped cover."""
        self.hass = hass
        self._config_entry = config_entry
        self._source_entity_id: str = config_entry.data[CONF_SOURCE_ENTITY]
        self._attr_unique_id = config_entry.entry_id
        self._attr_name = config_entry.title

        options = config_entry.options
        self._invert_open_closed: bool = options.get(CONF_INVERT_OPEN_CLOSED, False)
        self._open_close_mode: str = resolve_open_close_mode(options)
        self._invert_position: bool = options.get(CONF_INVERT_POSITION, False)
        self._invert_set_position: bool = options.get(CONF_INVERT_SET_POSITION, False)
        self._invert_direction: bool = options.get(CONF_INVERT_DIRECTION, False)

        entity_reg = er.async_get(hass)
        source_entry = entity_reg.async_get(self._source_entity_id)
        if source_entry and source_entry.device_id:
            device_reg = dr.async_get(hass)
            device = device_reg.async_get(source_entry.device_id)
            if device:
                self._attr_device_info = DeviceInfo(
                    identifiers=device.identifiers,
                    connections=device.connections,
                )

    async def async_added_to_hass(self) -> None:
        """Subscribe to source entity state changes."""
        self.async_on_remove(
            async_track_state_change_event(
                self.hass, [self._source_entity_id], self._handle_source_state_change
            )
        )
        self._update_from_source(self.hass.states.get(self._source_entity_id))

    @callback
    def _handle_source_state_change(
        self, event: Event[EventStateChangedData]
    ) -> None:
        """Update the wrapper when the source entity changes."""
        self._update_from_source(event.data["new_state"])
        self.async_write_ha_state()

    @callback
    def _update_from_source(self, state: State | None) -> None:
        """Remap the source entity's state onto this entity."""
        if state is None or state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            self._attr_available = False
            return

        self._attr_available = True

        remapped = self._remap_state(state.state)
        self._attr_is_opening = remapped == STATE_OPENING
        self._attr_is_closing = remapped == STATE_CLOSING
        if remapped in (STATE_OPEN, STATE_CLOSED):
            self._attr_is_closed = remapped == STATE_CLOSED
            if self._attr_is_closed:
                self._attr_current_cover_position = 0
            else:
                self._attr_current_cover_position = 100
        else:
            self._attr_is_closed = None

        position = state.attributes.get("current_position")
        if position is not None:
            self._attr_current_cover_position = (
                100 - position if self._invert_position else position
            )

        tilt = state.attributes.get("current_tilt_position")
        if tilt is not None:
            self._attr_current_cover_tilt_position = tilt

        device_class = state.attributes.get("device_class")
        if device_class is not None:
            self._attr_device_class = device_class

    def _remap_state(self, state_str: str) -> str:
        """Swap open/closed and/or opening/closing as configured."""
        swaps: dict[str, str] = {}
        if self._invert_open_closed:
            swaps[STATE_OPEN] = STATE_CLOSED
            swaps[STATE_CLOSED] = STATE_OPEN
        if self._invert_direction:
            swaps[STATE_OPENING] = STATE_CLOSING
            swaps[STATE_CLOSING] = STATE_OPENING
        return swaps.get(state_str, state_str)

    @property
    def supported_features(self) -> CoverEntityFeature:
        """Mirror the source entity's supported features."""
        state = self.hass.states.get(self._source_entity_id)
        features: int | None = None
        if state is not None:
            features = state.attributes.get(ATTR_SUPPORTED_FEATURES)
        if features is None:
            features = int(
                CoverEntityFeature.OPEN
                | CoverEntityFeature.CLOSE
                | CoverEntityFeature.STOP
            )
        if self._open_close_mode == MODE_SET_POSITION:
            # Open/close are implemented via SET_POSITION.
            features |= int(
                CoverEntityFeature.OPEN
                | CoverEntityFeature.CLOSE
                | CoverEntityFeature.SET_POSITION
            )
        return CoverEntityFeature(features)

    async def _async_call_command(
        self, service: str, data: dict[str, Any] | None = None
    ) -> None:
        """Forward a cover service call to the source entity."""
        await self.hass.services.async_call(
            COVER_DOMAIN,
            service,
            {ATTR_ENTITY_ID: self._source_entity_id, **(data or {})},
            blocking=True,
            context=self._context,
        )

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the cover."""
        if self._open_close_mode == MODE_REVERSED:
            await self._async_call_command(SERVICE_CLOSE_COVER)
        elif self._open_close_mode == MODE_SET_POSITION:
            await self._async_set_position(100)
        else:
            await self._async_call_command(SERVICE_OPEN_COVER)

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the cover."""
        if self._open_close_mode == MODE_REVERSED:
            await self._async_call_command(SERVICE_OPEN_COVER)
        elif self._open_close_mode == MODE_SET_POSITION:
            await self._async_set_position(0)
        else:
            await self._async_call_command(SERVICE_CLOSE_COVER)

    async def _async_set_position(self, position: int) -> None:
        """Move the cover to a position, applying the set-position inversion."""
        if self._invert_set_position:
            position = 100 - position
        await self._async_call_command(
            SERVICE_SET_COVER_POSITION, {ATTR_POSITION: position}
        )

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the cover."""
        await self._async_call_command(SERVICE_STOP_COVER)

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move the cover to a specific position."""
        await self._async_set_position(kwargs[ATTR_POSITION])

    async def async_open_cover_tilt(self, **kwargs: Any) -> None:
        """Open the cover tilt."""
        await self._async_call_command(SERVICE_OPEN_COVER_TILT)

    async def async_close_cover_tilt(self, **kwargs: Any) -> None:
        """Close the cover tilt."""
        await self._async_call_command(SERVICE_CLOSE_COVER_TILT)

    async def async_stop_cover_tilt(self, **kwargs: Any) -> None:
        """Stop the cover tilt."""
        await self._async_call_command(SERVICE_STOP_COVER_TILT)

    async def async_set_cover_tilt_position(self, **kwargs: Any) -> None:
        """Move the cover tilt to a specific position."""
        await self._async_call_command(
            SERVICE_SET_COVER_TILT_POSITION,
            {ATTR_TILT_POSITION: kwargs[ATTR_TILT_POSITION]},
        )
