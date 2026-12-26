import asyncio
import base64
import json
import os
import stat

import pytest
from fake_rivian import answer

from rivable import (
    Cloud,
    FileStore,
    Hub,
    Keys,
    MemoryStore,
    NotSetUpError,
    NotSupportedError,
    RefusedError,
    SignInError,
    Truck,
    live,
)
from rivable import protocol as p
from rivable.catalog import TOPICS

T = {t.key: t.name for t in TOPICS.values()}


def b64(x):
    return base64.b64encode(x).decode()


async def test_signing_in_with_a_code(rivian):
    rivian.code = "123456"
    store = MemoryStore()
    async with Cloud(store) as c:
        assert await c.sign_in("me@example.com", "right") is False
        with pytest.raises(SignInError):
            await c.enter_code("000000")
        assert not c.signed_in
        await c.enter_code(" 123456 ")
        assert c.signed_in and store.keys.user_session == "user"


async def test_a_wrong_password(rivian):
    async with Cloud(MemoryStore()) as c:
        with pytest.raises(SignInError):
            await c.sign_in("me@example.com", "wrong")
        with pytest.raises(SignInError):
            await c.vehicles()
        with pytest.raises(SignInError):
            await c.enter_code("1")


async def test_the_phone_key_from_nothing_to_paired_to_gone(rivian, signed_in):
    v = await signed_in.vehicle("truck")
    assert (v.model, v.year, v.phone) == ("R1T", 2022, None) and await signed_in.paired(v) is None
    v = await signed_in.add_key(v)
    assert v.phone.identity_id == "identity-0" and signed_in.store.keys.private_key
    assert await signed_in.paired(v) is False
    rivian.paired.add("identity-0")
    assert await signed_in.paired(v) is True
    await signed_in.add_key(v)
    assert len(rivian.phones) == 1                              # asked twice, added once
    await signed_in.remove_key(v)
    assert not rivian.phones


async def test_done_is_the_vehicles_word_and_it_is_asked_for_first(rivian, the_truck):
    out = await the_truck.do("charge_limit", 80)
    assert out and out.done is True
    assert rivian.sent == [("charging.energy.set_charge_limit", b"\x08\x50")] and rivian.order == ["asked", "sent"]


@pytest.mark.parametrize(("status", "error", "done", "why"), [
    (2, None, False, "failed"), (4, "no responders", False, "no responders"), (5, None, None, "timeout"),
    (0, None, None, "undefined"), (1, "but not really", False, "but not really")])
async def test_anything_else_is_not_done(rivian, the_truck, status, error, done, why):
    rivian.answers = [answer(1), answer(4, status, error)]
    out = await the_truck.do("defrost_on")
    assert not out and out.done is done and why in out.why


async def test_silence_and_a_dropped_line_are_unknown_not_failed(rivian, the_truck):
    rivian.answers = [answer(1)]
    assert (await the_truck.do("defrost_on", timeout=0.1)).done is None
    rivian.drop_after_send = True
    assert (await the_truck.do("defrost_on", timeout=2)).done is None


async def test_what_never_went_out_raises(rivian, the_truck):
    rivian.refuse_send = True
    with pytest.raises(RefusedError) as e:
        await the_truck.do("defrost_on")
    assert e.value.code == "FORBIDDEN"
    with pytest.raises(ValueError):
        await the_truck.do("make_coffee")
    rivian.features.remove("PET_COMFORT_CONTROL")
    bare = Truck(the_truck.cloud, await the_truck.cloud.vehicle())
    with pytest.raises(NotSupportedError):
        await bare.do("pet_comfort_on")
    assert rivian.sent == []


async def test_connecting_too_often_is_said_and_nothing_goes_out(rivian, the_truck):
    rivian.too_many = True
    with pytest.raises(RefusedError) as e:
        await the_truck.do("defrost_on")
    assert e.value.code == "RATE_LIMITED" and rivian.sent == []


async def test_no_key_no_command(rivian, signed_in):
    with pytest.raises(NotSetUpError):
        await Truck(signed_in, await signed_in.vehicle()).do("defrost_on")


async def test_reading(rivian, the_truck):
    rivian.said = {T["charging"]: b64(p._i(1, 2) + p._i(2, 3)), T["charge_limit"]: b64(p._i(1, 85)), T["battery"]: "%%%"}
    assert await the_truck.read("charging", T["charge_limit"]) == {
        "charging": {"plug": "plugged_in", "state": "charging"}, "charge_limit": {"percent": 85}}
    assert await the_truck.read("battery", timeout=0.1) == {}
    with pytest.raises(ValueError):
        await the_truck.read("mood")


async def test_a_gateway_that_never_says_hello(rivian, the_truck, monkeypatch):
    monkeypatch.setattr(live, "ACK_S", 0.05)
    rivian.no_ack = True
    rivian.said = {T["charge_limit"]: b64(p._i(1, 85))}
    assert await the_truck.read("charge_limit") == {"charge_limit": {"percent": 85}}


async def test_a_hub_keeps_the_state_and_comes_back(rivian, the_truck):
    rivian.said, rivian.drop_once = {T["charge_limit"]: b64(p._i(1, 85))}, True
    heard, first = [], asyncio.Event()
    async with Hub(the_truck.cloud, the_truck.vehicle) as hub:
        hub.on_change(lambda k, x: 1 / 0)                       # one listener's trouble is its own

        async def told(k, x):
            heard.append((k, x))
            first.set()
        stop = hub.on_change(told)
        await asyncio.wait_for(first.wait(), 2)
        while rivian.connections < 2:
            await asyncio.sleep(0.01)
        assert heard == [("charge_limit", {"percent": 85})] and hub.state["charge_limit"]["percent"] == 85
        assert await hub.do("defrost_on")
        stop()
        stop()


async def test_a_session_that_ended_is_said_not_retried(rivian, the_truck):
    ended = asyncio.Event()
    rivian.expired = True
    async with Hub(the_truck.cloud, the_truck.vehicle, on_signed_out=ended.set) as hub:
        await asyncio.wait_for(ended.wait(), 2)
        assert hub.signed_out and rivian.connections == 1


def test_the_file_is_the_owners_alone_and_keys_never_print(tmp_path):
    s = FileStore(tmp_path / "deep" / "keys.json")
    assert s.load() is None
    k = Keys(csrf="c", user_session="secret", private_key="PEM")
    s.save(k)
    assert s.load() == k and "secret" not in repr(k) and "PEM" not in repr(k)
    assert stat.S_IMODE(os.stat(s.path).st_mode) == 0o600
    s.path.write_text(json.dumps({"csrf": "c", "from_a_newer_version": 1}))
    assert s.load().csrf == "c"
