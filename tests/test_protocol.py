import base64
import uuid

import pytest

from rivable import protocol as p
from rivable import signing
from rivable.catalog import COMMANDS, TOPICS
from rivable.decode import READERS, decode

CID = uuid.UUID("00112233-4455-6677-8899-aabbccddeeff")
f = p._f


def b64(x):
    return base64.b64encode(x).decode()


def test_an_envelope_carries_the_command_and_its_signature():
    m = p.fields(base64.b64decode(p.envelope("a.b.c", b"\x08\x03", "veh", "id", b"\x11" * 32, 1_700_000_000.5, CID)))
    op = p.fields(p.fields(m[10][-1])[2][-1])
    assert (op[1][-1], op[4][-1], op[7][-1], m[16][-1]) == (b"a.b.c", b"\x08\x03", b"veh", CID.bytes)
    assert p.fields(op[5][-1]) == {1: [1_700_000_000], 2: [500_000_000]}
    assert len(p.fields(p.fields(m[17][-1])[1][-1])[2][-1]) == 32


def test_both_ends_derive_the_same_key():
    (a, a_pub), (b, b_pub) = signing.new_phone_key(), signing.new_phone_key()
    assert signing.shared_key(a, b_pub) == signing.shared_key(b, a_pub)
    assert signing.public_hex(a) == a_pub


@pytest.mark.parametrize("cut", range(1, 6))
def test_a_message_cut_short_is_an_error_not_a_reading(cut):
    whole = p._b(1, b"abcd") + f(2, 1.0)
    with pytest.raises(ValueError):
        p.fields(whole[:-cut] if cut < 5 else whole[:3])


def test_an_answer():
    assert p.answer(b64(p._i(3, 4) + p._b(5, p._i(1, 1)))) == {"progress": "complete", "status": "success", "error": None}
    assert p.answer(b64(p._i(3, 1))) == {"progress": "waking_up", "status": None, "error": None}
    assert p.answer(b64(p._i(3, 4) + p._b(5, p._i(1, 4) + p._b(2, p._b(2, b"nope")))))["error"] == "nope"
    assert p.answer("") is None and p.answer("not base64!") is None


@pytest.mark.parametrize(("name", "bad"), [("charge_limit", x) for x in (49, 101, 80.5, "lots", True, float("nan"), None)]
                         + [("driver_seat_heat", x) for x in (-1, 4, "hot")]
                         + [("cabin_temperature", x) for x in (15.9, 30, float("inf"), "warm")])
def test_a_value_the_vehicle_would_not_take_never_goes_out(name, bad):
    with pytest.raises(ValueError):
        COMMANDS[name].message(bad)


def test_values():
    assert COMMANDS["charge_limit"].message("80") == b"\x08\x50"
    assert COMMANDS["defrost_on"].message() == b"\x08\x03"
    with pytest.raises(ValueError):
        COMMANDS["defrost_on"].message(1)


def test_every_topic_has_a_reader_and_every_reader_a_topic():
    assert {t.key for t in TOPICS.values()} == set(READERS)


T = {t.key: t.name for t in TOPICS.values()}


def test_field_charging():
    m = f(1, 2.5) + f(2, 2.0) + f(4, 0.5) + p._i(6, 90) + f(7, 1.4) + p._i(8, 5) + p._i(9, 8)
    assert decode(T["field_outlet"], b64(m)) == {
        "kw": 1.4, "kwh": 2.5, "out_kwh": 2.0, "climate_kwh": 0.0, "system_kwh": 0.5, "outlets_kwh": 0.0, "minutes": 90,
        "range_used_km": 8, "range_per_hour_km": 5}
    bar = p._i(1, 71) + f(2, 1.4) + p._b(3, p._i(1, 1000)) + p._b(4, p._i(1, 1300)) + f(5, 5.0)
    assert decode(T["field_outlet_graph"], b64(p._b(1, bar))) == {
        "bars": [{"percent": 71, "kw": 1.4, "start": 1000, "end": 1300, "minutes": 5.0}]}


def test_readings():
    assert decode(T["charging"], b64(p._i(1, 2) + p._i(2, 3))) == {"plug": "plugged_in", "state": "charging"}
    assert decode(T["charging"], b64(p._i(1, 4)))["plug"] == "field_outlet"
    assert decode(T["charging"], b64(p._i(1, 2) + p._i(2, 99)))["state"] == "unknown_99"
    assert decode(T["pet_comfort"], "") == {"state": "off", "cabin": "comfortable"}
    assert decode(T["locks"], b64(p._b(1, p._i(1, 1) + p._i(2, 1)) + p._b(1, p._i(1, 9) + p._i(2, 2)))) == {
        "front_left_door": "locked", "right_gear_tunnel": "unlocked"}
    parked = decode(T["parked_energy"], b64(p._b(3, f(1, 2.5) + f(3, 1.25) + p._i(11, 95) + f(12, 1.0))))
    assert parked["this_park"]["outlets_kwh"] == 1.25 and parked["this_park"]["field_outlet_kwh"] == 1.0


# what a Gen 1 R1T on 2026.46.0 sent, 12-25: parked, plugged in, at its limit
REAL = {
    "battery": ("ChIJAAAAQDPTUUARAAAA4CjUXkASDw1nZsZBFc3MzEEdZ2amQRoAIAEwBA==",
                {"percent": 71.3, "capacity_kwh": 123.3, "cell_c": 24.8}),
    "charging": ("CAIQBBgB", {"plug": "plugged_in", "state": "complete"}),
    "charge_limit": ("CEY=", {"percent": 70}),
    "charge_time": ("", {"minutes": None}),
    "temperatures": ("HQAAsEElAACgQQ==", {"inside_c": 22.0, "outside_c": None, "set_c": 20.0}),
    "climate_hold": ("CAIQARgBIgA=", {"state": "off", "ends_at": None}),
    "defrost": ("CAQ=", {"state": "off"}),
    "climate": ("", {"state": "off"}),
    "pet_comfort": ("CAI=", {"state": "disabled", "cabin": "comfortable"}),
    "power": ("CAM=", {"state": "ready"}),
}


@pytest.mark.parametrize("key", REAL)
def test_what_a_real_truck_sent(key):
    assert decode(T[key], REAL[key][0]) == REAL[key][1]


def test_where_a_real_trucks_charge_went():
    got = decode(T["parked_energy"], (
        "CisNZmbWQBUzMzNAHczMDEAlnJnZPzV2gMFBPZy7IUFF0Cb+QE3SY8RAWKALEisNZmaWQBU1M/M/HcvMDEAlmpkZPzV1vYdBPZ9+20BFzib+QE3QoApAWOAD"
        "GiANzczMPhWamZk+Hc3MzD01ata4Pz3QoIo/RWrWuD5YBw=="))
    assert got["last_8h"] == {"kwh": 4.7, "climate_kwh": 1.9, "outlets_kwh": 2.2, "system_kwh": 0.6, "gear_guard_kwh": 0.0,
                              "field_outlet_kwh": 0.0, "minutes": 480}


def test_an_empty_message_is_not_a_flat_battery():
    assert decode(T["battery"], "") is None and decode(T["closures"], None) is None
    assert decode("some.other.topic", "") is None


def test_what_does_not_read_says_so():
    with pytest.raises(ValueError):
        decode(T["battery"], b64(b"\x0a\x09abc"))
