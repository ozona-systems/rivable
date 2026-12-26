"""What can be turned on and off. They turn when the vehicle says so, not when they're pressed."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import RivableEntry
from .entity import RivableEntity

SWITCHES = ("pet_comfort", "climate_hold", "defrost")


async def async_setup_entry(hass: HomeAssistant, entry: RivableEntry, add: AddEntitiesCallback) -> None:
    hub = entry.runtime_data
    if hub.vehicle.phone:
        add(RivableSwitch(hub, key, key) for key in SWITCHES if hub.truck.can(f"{key}_on"))


class RivableSwitch(RivableEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        state = (self.reading or {}).get("state")
        return {"on": True, "off": False, "disabled": False, "unavailable": False}.get(state)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.do(f"{self.topic}_on")

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.do(f"{self.topic}_off")
