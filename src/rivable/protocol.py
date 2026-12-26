"""The wire format: how a command is built and signed, and how the truck's word on it reads. docs/parallax.md

What each command and topic is lives in catalog.py; what the readings mean, in decode.py.
"""

import base64
import binascii
import hashlib
import hmac
import struct
import uuid

SEND = ("mutation SendRemoteCommand($vehicleId: String!, $model: String!, $parallaxPayloadB64: String!) { "
        "sendParallaxPayload(payload: $parallaxPayloadB64, meta: { vehicleId: $vehicleId model: $model "
        "isVehicleModelOp: true requiresWakeup: true } ) { success sequenceNumber } }")
MESSAGES = ("subscription ParallaxMessages($vehicleId: String!, $rvms: [String!]) { "
            "parallaxMessages(vehicleId: $vehicleId, rvms: $rvms) { payload timestamp rvm } }")
STATE = ("subscription vehicleCommandStatePx($vehicleId: String!, $commandId: String!) { "
         "vehicleCommandStatePx(vehicleId: $vehicleId, commandId: $commandId) { payload } }")

PROGRESS = {0: "unspecified", 1: "waking_up", 2: "validating", 3: "executing", 4: "complete"}
ANSWERS = {0: "undefined", 1: "success", 2: "failed", 3: "invalid_request", 4: "not_supported", 5: "timeout"}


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


def _f(f, x):
    return _vint(f << 3 | 5) + struct.pack("<f", x)


def envelope(topic, body, vehicle_id, identity_id, key, now, command_id=None):
    """One message as sendParallaxPayload takes it: the operation, in an envelope signed over the operation's bytes.
    key is signing.shared_key(). command_id is what the truck's answer comes back under."""
    cid = (command_id or uuid.uuid4()).bytes
    ms = int(now * 1000)
    stamp = _i(1, ms // 1000) + _i(2, ms % 1000 * 1_000_000)
    op = (_b(1, topic.encode()) + _i(2, 3) + _b(3, cid) + (_b(4, body) if body else b"") + _b(5, stamp)
          + _b(7, vehicle_id.encode()))
    sig = _i(1, 1) + _b(2, hmac.new(key, op, hashlib.sha256).digest())
    out = _b(10, _b(2, op)) + _b(12, stamp) + _b(16, cid) + _b(17, _b(1, sig) + _b(2, identity_id.encode()))
    return base64.b64encode(out).decode()


def answer(payload):
    """The truck's word on a command -> {progress, status, error}, None when it can't be read. status is None until
    there is a result."""
    try:
        m = fields(base64.b64decode(payload or "", validate=True))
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
