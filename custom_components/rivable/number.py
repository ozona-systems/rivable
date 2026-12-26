"""The charge limit."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import RivableEntry
from .entity import RivableEntity


async def async_setup_entry(hass: HomeAssistant, entry: RivableEntry, add: AddEntitiesCallback) -> None:
    hub = entry.runtime_data
    if hub.vehicle.phone and hub.truck.can("charge_limit"):
        add([ChargeLimit(hub, "charge_limit", "charge_limit")])


class ChargeLimit(RivableEntity, NumberEntity):
    _attr_native_min_value, _attr_native_max_value, _attr_native_step = 50, 100, 1
    _attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> int | None:
        return (self.reading or {}).get("percent")

    async def async_set_native_value(self, value: float) -> None:
        await self.do("charge_limit", value)
