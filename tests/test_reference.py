"""Byte for byte against rivian-python-client, which works these commands on real vehicles"""
import base64
import uuid

import pytest

from rivable import protocol, signing
from rivable.catalog import COMMANDS

ref = pytest.importorskip("rivian.parallax.vehicle_command")
from rivian.const import VehicleCommand as V  # noqa: E402
from rivian.parallax.comfort import encode_climate_hold, encode_pet_mode  # noqa: E402
from rivian.parallax.command import encode_command  # noqa: E402

LEVEL = {"level": 3}            # their 3 is level 2 for a seat, and for the wheel level 3
SAME = [
    ("lock", V.LOCK_ALL_CLOSURES_FEEDBACK, None, None), ("unlock", V.UNLOCK_ALL_CLOSURES, None, None),
    ("open_frunk", V.OPEN_FRUNK, None, None), ("close_frunk", V.CLOSE_FRUNK, None, None),
    ("open_tailgate", V.OPEN_LIFTGATE_UNLATCH_TAILGATE, None, None), ("close_liftgate", V.CLOSE_LIFTGATE, None, None),
    ("open_left_gear_tunnel", V.RELEASE_LEFT_SIDE_BIN, None, None),
    ("open_right_gear_tunnel", V.RELEASE_RIGHT_SIDE_BIN, None, None),
    ("open_charge_port", V.OPEN_CHARGE_PORT_DOOR, None, None), ("close_charge_port", V.CLOSE_CHARGE_PORT_DOOR, None, None),
    ("open_windows", V.OPEN_ALL_WINDOWS, None, None), ("close_windows", V.CLOSE_ALL_WINDOWS, None, None),
    ("gear_guard_video_on", V.ENABLE_GEAR_GUARD_VIDEO, None, None),
    ("gear_guard_video_off", V.DISABLE_GEAR_GUARD_VIDEO, None, None),
    ("climate_on", V.VEHICLE_CABIN_PRECONDITION_ENABLE, None, None),
    ("climate_off", V.VEHICLE_CABIN_PRECONDITION_DISABLE, None, None),
    ("cabin_temperature", V.CABIN_PRECONDITIONING_SET_TEMP, {"HVAC_set_temp": 21.5}, 21.5),
    ("defrost_on", V.CABIN_HVAC_DEFROST_DEFOG, {"level": 1}, None),
    ("defrost_off", V.CABIN_HVAC_DEFROST_DEFOG, {"level": 0}, None),
    ("driver_seat_heat", V.CABIN_HVAC_LEFT_SEAT_HEAT, LEVEL, 2),
    ("driver_seat_heat", V.CABIN_HVAC_LEFT_SEAT_HEAT, {"level": 0}, 0),
    ("passenger_seat_heat", V.CABIN_HVAC_RIGHT_SEAT_HEAT, LEVEL, 2),
    ("rear_left_seat_heat", V.CABIN_HVAC_REAR_LEFT_SEAT_HEAT, LEVEL, 2),
    ("rear_right_seat_heat", V.CABIN_HVAC_REAR_RIGHT_SEAT_HEAT, LEVEL, 2),
    ("driver_seat_vent", V.CABIN_HVAC_LEFT_SEAT_VENT, LEVEL, 2),
    ("passenger_seat_vent", V.CABIN_HVAC_RIGHT_SEAT_VENT, LEVEL, 2),
    ("wheel_heat", V.CABIN_HVAC_STEERING_HEAT, LEVEL, 3),
    ("start_charging", V.START_CHARGING, None, None), ("stop_charging", V.STOP_CHARGING, None, None),
    ("charge_limit", V.CHARGING_LIMITS, {"SOC_limit": 80}, 80),
]


@pytest.mark.parametrize(("name", "theirs", "params", "value"), SAME)
def test_the_same_message(name, theirs, params, value):
    c = COMMANDS[name]
    assert (c.topic, c.message(value)) == ref.encode_vehicle_command(theirs, params, model="R1T")
    assert c.feature == ref.vehicle_command_feature(theirs)


def test_every_command_is_checked_against_theirs():
    ours = {"pet_comfort_on": encode_pet_mode(True), "pet_comfort_off": encode_pet_mode(False),
            "climate_hold_on": encode_climate_hold(True), "climate_hold_off": encode_climate_hold(False),
            "open_liftgate": ref.encode_vehicle_command(V.OPEN_LIFTGATE_UNLATCH_TAILGATE, model="R1S")[1]}
    for name, body in ours.items():
        assert COMMANDS[name].message() == body
    assert set(COMMANDS) == {x[0] for x in SAME} | set(ours)


def test_the_same_signature():
    (a, _), (_, car) = signing.new_phone_key(), signing.new_phone_key()
    cid = uuid.uuid4()
    assert protocol.envelope("a.b.c", b"\x08\x01", "v", "i", signing.shared_key(a, car), 1798234590.123, cid) == encode_command(
        "v", "a.b.c", b"\x08\x01", identity_id="i", vehicle_key=car, private_key=base64.b64encode(a.encode()).decode(),
        command_id=str(cid), timestamp=1798234590123)
