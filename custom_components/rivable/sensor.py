"""Readings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import RivableEntry
from .entity import RivableEntity

KWH = {"device_class": SensorDeviceClass.ENERGY, "native_unit_of_measurement": UnitOfEnergy.KILO_WATT_HOUR}
KW = {"device_class": SensorDeviceClass.POWER, "native_unit_of_measurement": UnitOfPower.KILO_WATT,
      "state_class": SensorStateClass.MEASUREMENT}
CELSIUS = {"device_class": SensorDeviceClass.TEMPERATURE, "native_unit_of_measurement": UnitOfTemperature.CELSIUS,
           "state_class": SensorStateClass.MEASUREMENT}


@dataclass(frozen=True, kw_only=True)
class Reading(SensorEntityDescription):
    topic: str
    value: Callable[[dict[str, Any]], Any]


def _park(what: str) -> Callable[[dict[str, Any]], Any]:
    return lambda x: x.get("this_park", {}).get(what)


SENSORS = [
    Reading(key="battery", topic="battery", value=lambda x: x["percent"], device_class=SensorDeviceClass.BATTERY,
            native_unit_of_measurement=PERCENTAGE, state_class=SensorStateClass.MEASUREMENT),
    Reading(key="battery_capacity", topic="battery", value=lambda x: x["capacity_kwh"],
            device_class=SensorDeviceClass.ENERGY_STORAGE, native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
            state_class=SensorStateClass.MEASUREMENT),
    Reading(key="plug", topic="charging", value=lambda x: x["plug"]),
    Reading(key="charging", topic="charging", value=lambda x: x["state"]),
    Reading(key="charge_power", topic="charge_session", value=lambda x: x["kw"], **KW),
    Reading(key="charge_energy", topic="charge_session", value=lambda x: x["kwh"],
            state_class=SensorStateClass.TOTAL_INCREASING, **KWH),
    Reading(key="charge_time", topic="charge_time", value=lambda x: x["minutes"], device_class=SensorDeviceClass.DURATION,
            native_unit_of_measurement=UnitOfTime.MINUTES),
    Reading(key="field_outlet_power", topic="field_outlet", value=lambda x: x["kw"], **KW),
    Reading(key="field_outlet_energy", topic="field_outlet", value=lambda x: x["out_kwh"],
            state_class=SensorStateClass.TOTAL_INCREASING, **KWH),
    Reading(key="parked_energy", topic="parked_energy", value=_park("kwh"),
            state_class=SensorStateClass.TOTAL_INCREASING, **KWH),
    Reading(key="parked_outlets", topic="parked_energy", value=_park("outlets_kwh"),
            state_class=SensorStateClass.TOTAL_INCREASING, **KWH),
    Reading(key="inside_temperature", topic="temperatures", value=lambda x: x["inside_c"], **CELSIUS),
    Reading(key="outside_temperature", topic="temperatures", value=lambda x: x["outside_c"], **CELSIUS),
    Reading(key="power", topic="power", value=lambda x: x["state"]),
]


async def async_setup_entry(hass: HomeAssistant, entry: RivableEntry, add: AddEntitiesCallback) -> None:
    add(RivableSensor(entry.runtime_data, d) for d in SENSORS)


class RivableSensor(RivableEntity, SensorEntity):
    entity_description: Reading

    def __init__(self, hub, description: Reading) -> None:
        super().__init__(hub, description.key, description.topic)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        x = self.reading
        return None if x is None else self.entity_description.value(x)
