import base64
import time
import uuid

import pytest

import rivable
from rivable import protocol as p
from rivable import signing


def test_limit_bounds():
    assert p.fields(p.limit(80)) == {1: [80]}
    for bad in (49, 101, 0):
        with pytest.raises(ValueError):
            p.limit(bad)


def test_signed_envelope_carries_the_topic_and_a_signature():
    key = b"\x11" * 32
    cid = uuid.UUID(int=1)
    raw = rivable.signed("defrost_on", "veh-1", "id-1", key, 1_700_000_000.0, command_id=cid)
    m = p.fields(base64.b64decode(raw))
    op = p.fields(p.fields(m[10][-1])[2][-1])          # field 10 wraps field 2 = the operation
    assert op[1][-1] == b"comfort.cabin.set_defrost_defog"
    assert op[4][-1] == b"\x08\x03"                     # defrost_on payload
    assert m[16][-1] == cid.bytes                       # command id echoed
    sig = p.fields(p.fields(m[17][-1])[1][-1])
    assert len(sig[2][-1]) == 32                        # HMAC-SHA256 tag


def test_charge_limit_needs_an_explicit_payload():
    with pytest.raises(ValueError):
        rivable.signed("charge_limit", "v", "i", b"\x00" * 32, time.time())
    raw = p.envelope(p.LIMIT, p.limit(80), "v", "i", b"\x00" * 32, time.time())
    assert isinstance(raw, str) and base64.b64decode(raw)


def test_answer_reads_success_and_refusal():
    done = base64.b64encode(p._i(3, 4) + p._b(5, p._i(1, 1))).decode()
    assert p.answer(done) == {"progress": "complete", "status": "success", "error": None}
    refused = base64.b64encode(p._b(5, p._i(1, 4) + p._b(2, p._i(1, 7) + p._b(2, b"nope")))).decode()
    got = p.answer(refused)
    assert got["status"] == "not supported" and got["error"] == "nope"
    assert p.answer("") is None


def test_parked_decodes_the_windows():
    def f(n, x):
        return p._vint(n << 3 | 5) + __import__("struct").pack("<f", x)
    payload = base64.b64encode(p._b(3, f(1, 2.5) + f(3, 1.25) + p._i(11, 95))).decode()
    assert p.parked(payload)["this_park"] == {
        "kwh": {"total": 2.5, "climate": 0.0, "outlets": 1.25, "system": 0.0, "gear_guard": 0.0}, "minutes": 95}


def test_shared_key_is_symmetric_and_32_bytes():
    a_pem, a_pub = signing.new_phone_key()
    b_pem, b_pub = signing.new_phone_key()
    ka = signing.shared_key(a_pem, b_pub)
    kb = signing.shared_key(b_pem, a_pub)
    assert ka == kb and len(ka) == 32
