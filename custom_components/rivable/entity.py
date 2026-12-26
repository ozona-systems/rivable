"""What every entity here shares."""

from __future__ import annotations

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from rivable import Hub, RivableError

from .const import DOMAIN


class RivableEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub: Hub, key: str, topic: str) -> None:
        self.hub, self.topic = hub, topic
        self._attr_translation_key = key
        self._attr_unique_id = f"{hub.vehicle.id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, hub.vehicle.id)}, manufacturer="Rivian",
                                            name=hub.vehicle.name, model=hub.vehicle.model or None)

    @property
    def reading(self) -> dict | None:
        return self.hub.state.get(self.topic)

    @property
    def available(self) -> bool:
        return self.reading is not None and not self.hub.signed_out

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.hub.on_change(self._changed))

    def _changed(self, key: str, _reading: dict) -> None:
        if key == self.topic:
            self.async_write_ha_state()

    async def do(self, command: str, value: float | None = None) -> None:
        """the vehicle's own answer, or the reason there isn't one, on the screen that asked"""
        try:
            out = await self.hub.do(command, value)
        except (RivableError, ValueError) as e:
            raise HomeAssistantError(str(e)) from e
        if out.done is False:
            raise HomeAssistantError(f"{self.hub.vehicle.name} didn't do it: {out.why}")
        if out.done is None:
            raise HomeAssistantError(f"{self.hub.vehicle.name} hasn't confirmed it: {out.why}. It may still do it.")
