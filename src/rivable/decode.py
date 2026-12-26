"""What each topic's message means. decode(topic, payload) -> a plain dict, None for a topic it doesn't know."""

import base64
import binascii

from .protocol import fields

PLUG = {0: "starting", 1: "unplugged", 2: "plugged_in", 3: "error", 4: "field_outlet"}
CHARGING = {0: "unknown", 1: "ready", 2: "connecting", 3: "charging", 4: "complete", 5: "scheduled", 6: "vehicle_error",
            7: "station_error", 8: "stopped", 9: "station_stopped", 17: "waiting_on_charger", 19: "vehicle_stopped",
            24: "smart_charging_paused", 25: "charging"}
PET = {0: "off", 1: "on", 2: "disabled", 3: "fault"}
HOLD = {0: "unknown", 1: "unavailable", 2: "off", 3: "on", 4: "fault"}
DEFROST = {0: "unknown", 1: "on", 2: "on", 3: "on", 4: "off"}
CLIMATE = {0: "off", 1: "starting", 2: "on", 3: "on", 4: "holding", 5: "timed_out", 6: "battery_low", 7: "fault",
           8: "unavailable", 9: "finished"}
POWER = {1: "sleep", 2: "standby", 3: "ready", 4: "driving", 5: "restarting", 6: "updating", 7: "shutting_down"}
PLACES = {1: "front_left_door", 2: "front_right_door", 3: "rear_left_door", 4: "rear_right_door", 5: "frunk", 6: "tailgate",
          7: "liftgate", 8: "left_gear_tunnel", 9: "right_gear_tunnel", 10: "charge_port", 11: "tonneau",
          12: "front_left_window", 13: "front_right_window", 14: "rear_left_window", 15: "rear_right_window",
          16: "rear_window"}
LOCKS = {**{n: PLACES[n] for n in range(1, 11)}, 12: "console", 13: "glove_box", 14: "gear_guard_cable", 15: "tonneau"}
CLOSURE = {1: "open", 2: "closed", 3: "ajar", 4: "opening", 5: "closing"}
LOCK = {1: "locked", 2: "unlocked", 3: "partly_unlocked"}


def _n(m, n, default=0):
    return (m.get(n) or [default])[-1]


def _sub(m, n):
    return fields(m[n][-1]) if n in m else {}


def _word(words, n):
    return words.get(n, f"unknown_{n}")


def _r(m, n):
    return round(float(_n(m, n, 0.0)), 2)


def _battery(m):
    c, t = _sub(m, 1), _sub(m, 2)
    return {"percent": round(_n(c, 1, 0.0), 1), "capacity_kwh": round(_n(c, 2, 0.0), 1),
            **({"cell_c": round(_n(t, 1, 0.0), 1)} if t else {})}


def _charge_session(m):
    kw = _r(m, 9)
    return {"kw": kw, "kwh": _r(m, 1), "to_battery_kwh": _r(m, 2), "climate_kwh": _r(m, 3), "outlets_kwh": _r(m, 4),
            "system_kwh": _r(m, 5), "minutes": _n(m, 6), "minutes_left": _n(m, 7), "range_added_km": _n(m, 8)}


def _parked(m):
    out = {}
    for n, name in ((1, "last_24h"), (2, "last_8h"), (3, "this_park")):
        if n in m:
            w = _sub(m, n)
            out[name] = {"kwh": _r(w, 1), "climate_kwh": _r(w, 2), "outlets_kwh": _r(w, 3), "system_kwh": _r(w, 4),
                         "gear_guard_kwh": _r(w, 5), "field_outlet_kwh": _r(w, 12), "minutes": _n(w, 11)}
    return out


def _field_outlet(m):
    """the V2L session. The vehicle leaves out what is zero"""
    return {"kw": _r(m, 7), "kwh": _r(m, 1), "out_kwh": _r(m, 2), "climate_kwh": _r(m, 3), "system_kwh": _r(m, 4),
            "outlets_kwh": _r(m, 5), "minutes": _n(m, 6), "range_used_km": _n(m, 9), "range_per_hour_km": _n(m, 8)}


def _field_outlet_graph(m):
    return {"bars": [{"percent": _n(b, 1), "kw": _r(b, 2), "start": _n(_sub(b, 3), 1) or None, "end": _n(_sub(b, 4), 1) or None,
                      "minutes": _r(b, 5)} for b in map(fields, m.get(1, []))]}


def _temperatures(m):
    return {"inside_c": round(_n(m, 3), 1) if 3 in m else None, "outside_c": round(_n(m, 2), 1) if 2 in m else None,
            "set_c": round(_n(m, 4), 1) if 4 in m else None}


def _each(names, words):
    def read(m):
        return {names[_n(x, 1)]: _word(words, _n(x, 2)) for x in map(fields, m.get(1, [])) if _n(x, 1) in names and 2 in x}
    return read


READERS = {
    "battery": _battery,
    "charging": lambda m: {"plug": _word(PLUG, _n(m, 1)), "state": _word(CHARGING, _n(m, 2))},
    "charge_limit": lambda m: {"percent": _n(m, 1, None)},
    "charge_time": lambda m: {"minutes": _n(m, 2) if _n(m, 1) == 1 else None},
    "charge_session": _charge_session,
    "parked_energy": _parked,
    "field_outlet": _field_outlet,
    "field_outlet_graph": _field_outlet_graph,
    "pet_comfort": lambda m: {"state": _word(PET, _n(m, 1)), "cabin": _word({0: "comfortable", 1: "cold", 2: "hot"}, _n(m, 3))},
    "climate_hold": lambda m: {"state": _word(HOLD, _n(m, 1)), "ends_at": _n(_sub(m, 4), 1) or None},
    "defrost": lambda m: {"state": _word(DEFROST, _n(m, 1))},
    "climate": lambda m: {"state": _word(CLIMATE, _n(m, 1))},
    "temperatures": _temperatures,
    "locks": _each(LOCKS, LOCK),
    "closures": _each(PLACES, CLOSURE),
    "power": lambda m: {"state": _word(POWER, _n(m, 1))},
}


# an empty message says "nothing" or "off" on most topics. On these it says nothing at all, so it isn't a reading
NEVER_EMPTY = {"battery", "charging", "charge_limit", "climate_hold", "defrost", "temperatures", "locks", "closures", "power"}


def decode(topic, payload):
    """ValueError when the message can't be read as what the topic carries"""
    from .catalog import TOPICS
    t = TOPICS.get(topic)
    if t is None or (not payload and t.key in NEVER_EMPTY):
        return None
    try:
        return READERS[t.key](fields(base64.b64decode(payload or "", validate=True)))
    except (TypeError, AttributeError, binascii.Error) as e:
        raise ValueError(f"{topic} didn't read") from e
