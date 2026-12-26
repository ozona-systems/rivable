"""Setting up: sign in, the code, which vehicle, and the phone key."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from rivable import Cloud, Keys, MemoryStore, RivableError, SignInError
from rivable.pairing import in_setup, pair

from .const import CONF_KEYS, CONF_VEHICLE, DOMAIN

SIGN_IN = vol.Schema({vol.Required("email"): str, vol.Required("password"): str})


class RivableFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self.cloud: Cloud | None = None
        self.vehicles: dict = {}
        self.again = None               # the entry being signed in again

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return PairFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            keys = Keys.from_dict(self.again.data[CONF_KEYS]) if self.again else None
            self.cloud = Cloud(MemoryStore(keys), async_get_clientsession(self.hass))
            try:
                if not await self.cloud.sign_in(user_input["email"], user_input["password"]):
                    return await self.async_step_code()
                return await self._signed_in()
            except SignInError:
                errors["base"] = "invalid_auth"
            except RivableError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="user", data_schema=SIGN_IN, errors=errors)

    async def async_step_code(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            try:
                await self.cloud.enter_code(user_input["code"])
                return await self._signed_in()
            except SignInError:
                errors["base"] = "invalid_code"
            except RivableError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="code", data_schema=vol.Schema({vol.Required("code"): str}), errors=errors)

    async def _signed_in(self) -> ConfigFlowResult:
        if self.again:
            return self.async_update_reload_and_abort(
                self.again, data={**self.again.data, CONF_KEYS: self.cloud.keys.to_dict()})
        self.vehicles = {v.id: v for v in await self.cloud.vehicles()}
        if not self.vehicles:
            return self.async_abort(reason="no_vehicles")
        return await self.async_step_vehicle()

    async def async_step_vehicle(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            v = self.vehicles[user_input["vehicle"]]
            await self.async_set_unique_id(v.id)
            self._abort_if_unique_id_configured()
            try:
                if user_input["commands"]:
                    await self.cloud.add_key(v)
                return self.async_create_entry(title=v.name, data={
                    CONF_VEHICLE: v.id, CONF_KEYS: self.cloud.keys.to_dict()})
            except RivableError:
                errors["base"] = "key_refused"
        return self.async_show_form(step_id="vehicle", errors=errors, data_schema=vol.Schema({
            vol.Required("vehicle", default=next(iter(self.vehicles))): vol.In({k: v.name for k, v in self.vehicles.items()}),
            vol.Required("commands", default=True): bool}))

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        self.again = self._get_reauth_entry()
        return await self.async_step_user()


class PairFlow(OptionsFlow):
    """Configure, on a vehicle that's set up: pair the phone key, sitting in it"""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            hub = self.config_entry.runtime_data
            try:
                if await hub.truck.cloud.paired(hub.vehicle):
                    return self.async_abort(reason="already_paired")
                device = self._nearby(hub.vehicle)
                if device is None:
                    errors["base"] = "not_found"
                else:
                    await pair(hub.truck.cloud, hub.vehicle, device)
                    return self.async_abort(reason="paired")
            except RivableError:
                errors["base"] = "not_paired"
        return self.async_show_form(step_id="init", errors=errors)

    def _nearby(self, vehicle):
        from homeassistant.components import bluetooth
        return next((x.device for x in bluetooth.async_discovered_service_info(self.hass, connectable=True)
                     if in_setup(vehicle, x.name, x.service_uuids)), None)
