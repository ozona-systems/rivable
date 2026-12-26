"""The Parallax wire format: how a command is built and signed, and how the truck's answers and readings decode.

A message is one topic, its payload a base64 protobuf. Commands go through the SendRemoteCommand mutation and the
truck answers on the vehicleCommandStatePx subscription; readings come on parallaxMessages. Signing is in signing.py.
"""

import base64
import binascii
import hashlib
import hmac
import struct
import uuid

QUERY = ("subscription ParallaxMessages($vehicleId: String!, $rvms: [String!]) { "
         "parallaxMessages(vehicleId: $vehicleId, rvms: $rvms) { payload timestamp rvm } }")
SEND = ("mutation SendRemoteCommand($vehicleId: String!, $model: String!, $parallaxPayloadB64: String!) { "
        "sendParallaxPayload(payload: $parallaxPayloadB64, meta: { vehicleId: $vehicleId model: $model "
        "isVehicleModelOp: true requiresWakeup: true } ) { success sequenceNumber } }")
STATE = ("subscription vehicleCommandStatePx($vehicleId: String!, $commandId: String!) { "
         "vehicleCommandStatePx(vehicleId: $vehicleId, commandId: $commandId) { payload } }")

BREAKDOWN = "energy_edge_compute.graphs.charge_session_breakdown"
GRAPH = "energy_edge_compute.graphs.charging_graph_global"
PARKED = "energy_edge_compute.graphs.parked_energy_distributions"
TOPICS = (BREAKDOWN, GRAPH)
OLD_S = 180
MAX_KW = 500

PET, HOLD, DEFROST = "comfort.cabin.set_pet_mode", "comfort.cabin.set_climate_hold", "comfort.cabin.set_defrost_defog"
LIMIT = "charging.energy.set_charge_limit"
# name -> (topic, payload). payload None means built at call time (charge_limit -> limit()).
COMMANDS = {"pet_comfort_on": (PET, b"\x08\x01"), "pet_comfort_off": (PET, b"\x08\x02"),
            "climate_hold_on": (HOLD, b"\x08\x01"), "climate_hold_off": (HOLD, b"\x08\x02"),
            "defrost_on": (DEFROST, b"\x08\x03"), "defrost_off": (DEFROST, b"\x08\x04"),
            "charge_limit": (LIMIT, None)}
LIMITS = (50, 100)
PROGRESS = {1: "waking up", 2: "checking", 3: "doing it", 4: "complete"}
ANSWERS = {0: "undefined", 1: "success", 2: "failed", 3: "invalid request", 4: "not supported", 5: "timeout"}


def _varint(b, i):
    n = shift = 0
    while True:
        c = b[i]
        i += 1
        n |= (c & 0x7F) << shift
        if not c & 0x80:
            return n, i
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")


def fields(b):
    """a protobuf message as {field: [value]}: ints, floats, doubles and bytes. ValueError when it isn't one"""
    out, i = {}, 0
    try:
        while i < len(b):
            tag, i = _varint(b, i)
            wire = tag & 7
            if wire == 0:
                v, i = _varint(b, i)
            elif wire == 1:
                v, i = struct.unpack_from("<d", b, i)[0], i + 8
            elif wire == 5:
                v, i = struct.unpack_from("<f", b, i)[0], i + 4
            elif wire == 2:
                n, i = _varint(b, i)
                if i + n > len(b):
                    raise ValueError("cut short")
                v, i = b[i:i + n], i + n
            else:
                raise ValueError(f"wire type {wire}")
            out.setdefault(tag >> 3, []).append(v)
    except (IndexError, struct.error) as e:
        raise ValueError("cut short") from e
    return out


def _vint(n):
    out = bytearray()
    while True:
        out.append(n & 0x7F | (0x80 if n > 0x7F else 0))
        n >>= 7
        if not n:
            return bytes(out)


def _i(f, n):
    return _vint(f << 3) + _vint(n) if n else b""


def _b(f, b):
    return _vint(f << 3 | 2) + _vint(len(b)) + b


def limit(percent):
    """charge_limit's payload. ValueError outside what the truck's own screen offers"""
    n = int(round(float(percent)))
    if not LIMITS[0] <= n <= LIMITS[1]:
        raise ValueError(f"the charge limit goes from {LIMITS[0]} to {LIMITS[1]}%")
    return _i(1, n)


def envelope(topic, body, vehicle_id, identity_id, key, now, command_id=None):
    """one message as sendParallaxPayload's payload: the operation in an envelope, HMAC-signed over its bytes with the
    derived key (signing.shared_key). command_id ties it to the answer on vehicleCommandStatePx."""
    cid = (command_id or uuid.uuid4()).bytes
    ms = int(now * 1000)
    stamp = _i(1, ms // 1000) + _i(2, ms % 1000 * 1_000_000)
    op = (_b(1, topic.encode()) + _i(2, 3) + _b(3, cid) + (_b(4, body) if body else b"") + _b(5, stamp)
          + _b(7, vehicle_id.encode()))
    sig = _i(1, 1) + _b(2, hmac.new(key, op, hashlib.sha256).digest())
    out = _b(10, _b(2, op)) + _b(12, stamp) + _b(16, cid) + _b(17, _b(1, sig) + _b(2, identity_id.encode()))
    return base64.b64encode(out).decode()


def signed(which, vehicle_id, identity_id, key, now, command_id=None):
    """a COMMANDS name, enveloped. charge_limit needs its percent -> use envelope(LIMIT, limit(p), ...) directly"""
    topic, body = COMMANDS[which]
    if body is None:
        raise ValueError(f"{which} needs a payload; build it with envelope() and limit()")
    return envelope(topic, body, vehicle_id, identity_id, key, now, command_id)


def answer(payload):
    """what the truck says about a command -> {progress, status, error}, None when unreadable. Only complete+success
    is done; failed, invalid request and not supported mean it didn't."""
    try:
        m = fields(base64.b64decode(payload or ""))
        if not m:
            return None
        out = {"progress": PROGRESS.get((m.get(3) or [0])[-1], "unknown"), "status": None, "error": None}
        if 5 in m:
            r = fields(m[5][-1])
            out["status"] = ANSWERS.get((r.get(1) or [0])[-1], "unknown")
            e = fields(r[2][-1]) if 2 in r else {}
        else:
            e = fields(m[4][-1]) if 4 in m else {}
            if e:
                out["status"] = "failed"
        if e:
            out["error"] = (e.get(2) or [b""])[-1].decode("utf-8", "replace") or f"code {(e.get(1) or [0])[-1]}"
        return out
    except (ValueError, TypeError, AttributeError, binascii.Error):
        return None


def parked(payload):
    """where the energy went while parked -> {last_24h, last_8h, this_park: {kwh: {total, climate, outlets, system,
    gear_guard}, minutes}}. A window the truck doesn't send is left out. Outlets read low on a charger."""
    out = {}
    m = fields(base64.b64decode(payload or ""))
    for n, name in ((1, "last_24h"), (2, "last_8h"), (3, "this_park")):
        if n in m:
            w = fields(m[n][-1])
            out[name] = {"kwh": {k: round((w.get(i) or [0.0])[-1], 2) for i, k in
                                 ((1, "total"), (2, "climate"), (3, "outlets"), (4, "system"), (5, "gear_guard"))},
                         "minutes": (w.get(11) or [0])[-1]}
    return out
