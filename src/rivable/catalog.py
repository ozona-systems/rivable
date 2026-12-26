"""Every command rivable can send and every topic it can read. docs/coverage.md is written from this file
(python -m rivable.coverage), so the docs and the code can't disagree.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

from .protocol import _b, _f, _i, _vint

CONFIRMED = "confirmed"         # done on a real vehicle, on its own word
UNTESTED = "untested"           # built the way the Rivian app and rivian-python-client do; not tried on a vehicle by us
REFUSED = "refused"             # tried, and it can't be done with an enrolled key

FRUNK, TAILGATE, LIFTGATE, BIN_LEFT, BIN_RIGHT, CHARGE_PORT, WINDOWS = 5, 6, 7, 8, 9, 10, 10000
WHEEL, SEATS = 1, {"driver": 5, "passenger": 7, "rear_left": 8, "rear_right": 10}
HEAT, VENT = 1, 2


def _percent(x):
    n = _whole(x, 50, 100, "the charge limit is a whole percent from 50 to 100")
    return _i(1, n)


def _whole(x, lo, hi, say):
    try:
        n = float(x)
    except (TypeError, ValueError):
        raise ValueError(say) from None
    if isinstance(x, bool) or not math.isfinite(n) or n != int(n) or not lo <= n <= hi:
        raise ValueError(say)
    return int(n)


def _celsius(x):
    say = "the cabin temperature is 16 to 29 °C"
    try:
        t = float(x)
    except (TypeError, ValueError):
        raise ValueError(say) from None
    if isinstance(x, bool) or not 16 <= t <= 29:
        raise ValueError(say)
    return _f(1, t)


def _surface(surface, kind):
    def build(x):
        n = _whole(x, 0, 3, "the level is 0 (off) to 3")
        return _i(1, surface) + _i(2, n) + _i(3, 2 if n else 1) + _i(4, kind)
    return build


def _closure(n):
    return _b(1, _vint(n))


@dataclass(frozen=True)
class Command:
    name: str
    topic: str
    does: str
    feature: str                                    # what Rivian must list the vehicle as able to do
    body: bytes | Callable = b""                    # its message, or what builds it from a value
    status: str = UNTESTED
    note: str = ""
    value: str = ""                                 # what the value is, for a command that takes one
    opens: bool = False                             # unlocks, opens or moves something: a person should have asked for it

    def message(self, value=None):
        if callable(self.body):
            if value is None:
                raise ValueError(f"{self.name} needs a value: {self.value}")
            return self.body(value)
        if value is not None:
            raise ValueError(f"{self.name} doesn't take a value")
        return self.body


_LIST = [
    Command("pet_comfort_on", "comfort.cabin.set_pet_mode", "Pet Comfort on", "PET_COMFORT_CONTROL", b"\x08\x01",
            status=CONFIRMED),
    Command("pet_comfort_off", "comfort.cabin.set_pet_mode", "Pet Comfort off", "PET_COMFORT_CONTROL", b"\x08\x02",
            CONFIRMED),
    Command("climate_hold_on", "comfort.cabin.set_climate_hold", "Climate hold on", "CLM_HOLD", b"\x08\x01", CONFIRMED),
    Command("climate_hold_off", "comfort.cabin.set_climate_hold", "Climate hold off", "CLM_HOLD", b"\x08\x02", CONFIRMED),
    Command("defrost_on", "comfort.cabin.set_defrost_defog", "Defrost on", "PVS_COMF_CMD", b"\x08\x03", CONFIRMED),
    Command("defrost_off", "comfort.cabin.set_defrost_defog", "Defrost off", "PVS_COMF_CMD", b"\x08\x04", CONFIRMED),
    Command("climate_on", "comfort.cabin.enable_preconditioning", "Warm or cool the cabin", "PVS_COMF_CMD", status=CONFIRMED),
    Command("climate_off", "comfort.cabin.disable_preconditioning", "Stop that", "PVS_COMF_CMD", status=CONFIRMED),
    Command("cabin_temperature", "comfort.cabin.set_preconditioning_temperature", "The cabin temperature", "PVS_COMF_CMD",
            _celsius, value="°C, 16 to 29", status=CONFIRMED),
    *(Command(f"{seat}_seat_heat", "comfort.cabin.set_cabin_surface", f"{seat.replace('_', ' ').capitalize()} seat heat",
              "PVS_COMF_CMD", _surface(n, HEAT), CONFIRMED,
              value="0 (off) to 3") for seat, n in SEATS.items()),
    *(Command(f"{seat}_seat_vent", "comfort.cabin.set_cabin_surface", f"{seat.capitalize()} seat cooling", "PVS_COMF_CMD",
              _surface(SEATS[seat], VENT), CONFIRMED, value="0 (off) to 3") for seat in ("driver", "passenger")),
    Command("wheel_heat", "comfort.cabin.set_cabin_surface", "Steering wheel heat", "PVS_COMF_CMD", _surface(WHEEL, HEAT),
            value="0 (off) to 3", status=CONFIRMED),
    Command("charge_limit", "charging.energy.set_charge_limit", "The charge limit", "PVS_ENRG_CMD", _percent, CONFIRMED,
            value="%, 50 to 100"),
    Command("start_charging", "charging.energy.start_charging", "Start charging", "PVS_ENRG_CMD", status=CONFIRMED),
    Command("stop_charging", "charging.energy.stop_charging", "Stop charging", "PVS_ENRG_CMD", status=CONFIRMED),
    Command("lock", "body.locks.lock", "Lock everything", "PVS_BD_CMD", status=CONFIRMED),
    Command("unlock", "body.locks.unlock", "Unlock everything", "PVS_BD_CMD", b"\x08\x01", opens=True, status=CONFIRMED),
    Command("open_frunk", "body.closures.open", "Open the frunk", "PVS_BD_CMD", _closure(FRUNK), opens=True, status=CONFIRMED),
    Command("close_frunk", "body.closures.close", "Close the frunk", "PVS_BD_CMD", _closure(FRUNK),
            opens=True, status=CONFIRMED),
    Command("open_tailgate", "body.closures.open", "Drop the tailgate (R1T)", "PVS_BD_CMD", _closure(TAILGATE), opens=True),
    Command("open_liftgate", "body.closures.open", "Open the liftgate (R1S)", "PVS_BD_CMD", _closure(LIFTGATE), opens=True),
    Command("close_liftgate", "body.closures.close", "Close the liftgate (R1S)", "PVS_BD_CMD", _closure(LIFTGATE), opens=True),
    Command("open_left_gear_tunnel", "body.closures.open", "Release the left gear tunnel door (R1T)", "PVS_BD_CMD",
            _closure(BIN_LEFT), opens=True),
    Command("open_right_gear_tunnel", "body.closures.open", "Release the right gear tunnel door (R1T)", "PVS_BD_CMD",
            _closure(BIN_RIGHT), opens=True),
    Command("open_charge_port", "body.closures.open", "Open the charge port door", "PVS_BD_CMD", _closure(CHARGE_PORT),
            opens=True),
    Command("close_charge_port", "body.closures.close", "Close the charge port door", "PVS_BD_CMD", _closure(CHARGE_PORT),
            opens=True),
    Command("open_windows", "body.closures.open", "Open the windows", "PVS_BD_CMD", _closure(WINDOWS),
            opens=True, status=CONFIRMED),
    Command("close_windows", "body.closures.close", "Close the windows", "PVS_BD_CMD", _closure(WINDOWS),
            opens=True, status=CONFIRMED),
    Command("gear_guard_video_on", "security.video_monitoring.enable_video_monitoring", "Gear Guard video on", "PVS_SEC_CMD",
            status=CONFIRMED),
    Command("gear_guard_video_off", "security.video_monitoring.disable_video_monitoring", "Gear Guard video off",
            "PVS_SEC_CMD", status=CONFIRMED),
]
COMMANDS = {c.name: c for c in _LIST}

# In the Rivian app, and left out here on purpose: (what, topic, status, why)
LEFT_OUT = [
    ("Honk", "vehicle.horn.honk", REFUSED, "Rivian answers FORBIDDEN to an enrolled key, this way and the older one"),
    ("Media", "media.remote_control.*", UNTESTED,
     "a Gen 1 R1T has nothing listening for it, so there was nothing to test against. "
     "The messages are in [parallax.md](parallax.md#media)"),
    ("Flash the lights", "body.lights.flash", UNTESTED, "works the older way (sendVehicleCommand) in rivian-python-client"),
    ("Panic alarm", "security.alarm.enable_panic", UNTESTED, "it sets off a siren"),
    ("Live camera, video download", "security.video_monitoring.start_*", UNTESTED,
     "needs a video connection; rivian-python-client has it"),
    ("Install an update", "ota.install.install_now", UNTESTED, "it takes the vehicle out of use, and can't be undone"),
]


@dataclass(frozen=True)
class Topic:
    name: str
    key: str                    # what its reading is called
    says: str
    status: str = UNTESTED


_PX, _GRAPHS = "comfort.cabin.", "energy_edge_compute.graphs."
TOPICS = {t.name: t for t in [
    Topic("energy.high_voltage.battery_state", "battery", "charge in %, the pack's capacity, cell temperature", CONFIRMED),
    Topic("charging.session.status", "charging", "what's plugged in, and whether it charges", CONFIRMED),
    Topic("charging.session.soc_slider", "charge_limit", "the charge limit", CONFIRMED),
    Topic("charging.session.time_estimation", "charge_time", "minutes left to the limit", CONFIRMED),
    Topic(_GRAPHS + "charge_session_breakdown", "charge_session", "this charge: kW, kWh, and where it went", CONFIRMED),
    Topic(_GRAPHS + "parked_energy_distributions", "parked_energy", "where the charge went while parked", CONFIRMED),
    Topic(_GRAPHS + "v2l_session_breakdown", "field_outlet", "field charging: kW going out, kWh used"),
    Topic(_GRAPHS + "v2l_graph", "field_outlet_graph", "field charging, bar by bar"),
    Topic(_PX + "pet_mode_status", "pet_comfort", "Pet Comfort, and whether the cabin is holding", CONFIRMED),
    Topic(_PX + "climate_hold_status", "climate_hold", "climate hold, and when it ends", CONFIRMED),
    Topic(_PX + "defrost_defog_status", "defrost", "defrost", CONFIRMED),
    Topic(_PX + "cabin_preconditioning_status", "climate", "warming or cooling the cabin", CONFIRMED),
    Topic(_PX + "cabin_temperatures", "temperatures", "inside, outside and what it's set to, °C", CONFIRMED),
    Topic("body.locks.states", "locks", "each lock", CONFIRMED),
    Topic("body.closures.states", "closures", "each door, window, bin and gate", CONFIRMED),
    Topic("vehicle.power.state", "power", "asleep, standby, ready or driving", CONFIRMED),
]}
