"""The integration in a real Home Assistant, against the stand-in Rivian"""
import asyncio
import base64
import json
from pathlib import Path

import pytest
from fake_rivian import answer
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError

from rivable import COMMANDS, TOPICS, __version__
from rivable import protocol as p

T = {t.key: t.name for t in TOPICS.values()}
HERE = Path(__file__).parents[2] / "custom_components" / "rivable"


async def set_up(hass, commands=True):
    r = await hass.config_entries.flow.async_init("rivable", context={"source": "user"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"email": "me", "password": "wrong"})
    assert r["errors"] == {"base": "invalid_auth"}
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"email": "me", "password": "right"})
    if r["step_id"] == "code":
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"code": "0"})
        assert r["errors"] == {"base": "invalid_code"}
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"code": "123456"})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"vehicle": "01-1", "commands": commands})
    assert r["type"] is FlowResultType.CREATE_ENTRY and r["title"] == "Truck"
    return r["result"]


async def until(hass, entity, state):
    async with asyncio.timeout(3):
        while (s := hass.states.get(entity)) is None or s.state != state:
            await asyncio.sleep(0.01)


async def test_from_signing_in_to_a_switch_that_tells_the_truth(hass, rivian):
    rivian.code = "123456"
    rivian.said = {T["charge_limit"]: base64.b64encode(p._i(1, 85)).decode(), T["pet_comfort"]: "",
                   T["charging"]: base64.b64encode(p._i(1, 2) + p._i(2, 3)).decode()}
    entry = await set_up(hass)
    await until(hass, "number.truck_charge_limit", "85")
    await until(hass, "switch.truck_pet_comfort", "off")
    await until(hass, "sensor.truck_plug", "plugged_in")
    assert hass.states.get("sensor.truck_battery").state == "unavailable"       # never said: not zero
    await hass.services.async_call("number", "set_value", {"entity_id": "number.truck_charge_limit", "value": 70},
                                   blocking=True)
    assert rivian.sent[-1] == ("charging.energy.set_charge_limit", b"\x08\x46")
    rivian.answers = [answer(4, 4, "no responders")]
    with pytest.raises(HomeAssistantError, match="no responders"):
        await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.truck_pet_comfort"}, blocking=True)
    assert hass.states.get("switch.truck_pet_comfort").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_reading_only_adds_no_key_and_no_controls(hass, rivian):
    entry = await set_up(hass, commands=False)
    await hass.async_block_till_done()
    assert rivian.phones == {} and hass.states.get("switch.truck_defrost") is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_ended_session_asks_to_sign_in_again_and_keeps_the_key(hass, rivian):
    entry = await set_up(hass)
    key = entry.data["keys"]["private_key"]
    await hass.config_entries.async_unload(entry.entry_id)
    rivian.expired = True
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flow = hass.config_entries.flow.async_progress()[0]
    assert flow["context"]["source"] == "reauth"
    rivian.expired = False
    r = await hass.config_entries.flow.async_configure(flow["flow_id"], {"email": "me", "password": "right"})
    assert r["reason"] == "reauth_successful" and entry.data["keys"]["private_key"] == key
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_pairing_from_configure(hass, rivian, monkeypatch):
    from custom_components.rivable import config_flow
    entry = await set_up(hass)
    asked = []

    async def fake_pair(cloud, vehicle, device):
        asked.append((vehicle.id, device))
        rivian.paired.add(vehicle.phone.identity_id)
    monkeypatch.setattr(config_flow, "pair", fake_pair)
    near = {"it": None}
    monkeypatch.setattr(config_flow.PairFlow, "_nearby", lambda self, v: near["it"])
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {})
    assert r["errors"] == {"base": "not_found"}
    near["it"] = "the truck"
    r = await hass.config_entries.options.async_configure(r["flow_id"], {})
    assert r["reason"] == "paired" and asked == [("01-1", "the truck")]
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {})
    assert r["reason"] == "already_paired" and len(asked) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_the_words_and_versions_agree():
    from custom_components.rivable.sensor import SENSORS
    from custom_components.rivable.switch import SWITCHES
    s = json.loads((HERE / "translations" / "en.json").read_text())
    assert set(s["entity"]["sensor"]) == {d.key for d in SENSORS} and set(s["entity"]["switch"]) == set(SWITCHES)
    assert all(d.topic in T for d in SENSORS) and all(f"{x}_{y}" in COMMANDS for x in SWITCHES for y in ("on", "off"))
    m = json.loads((HERE / "manifest.json").read_text())
    assert m["version"] == __version__ and m["requirements"] == [f"rivable[pair]=={__version__}"]
