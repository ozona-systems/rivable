import pytest

from rivable import NotSetUpError, RivableError, pairing

ble = pytest.importorskip("rivian.ble")


async def test_pairing_hands_over_our_key(rivian, the_truck, monkeypatch):
    got = {}

    async def fake(device, phone_id, vas_id, vehicle_key, private_key, *, device_model):
        from rivian.utils import decode_private_key, encode_public_key
        ours = encode_public_key(decode_private_key(private_key).public_key())
        got.update(phone_id=phone_id, vas=vas_id, car=vehicle_key, ours=ours)
        return got.pop("ok", True)
    monkeypatch.setattr(ble, "pair_phone", fake)
    await pairing.pair(the_truck.cloud, the_truck.vehicle, device=object())
    assert got == {"phone_id": "ph", "vas": "vas", "car": rivian.pub, "ours": next(iter(rivian.phones))}
    got["ok"] = False
    with pytest.raises(RivableError):
        await pairing.pair(the_truck.cloud, the_truck.vehicle, device=object())


async def test_no_key_nothing_to_pair(signed_in):
    with pytest.raises(NotSetUpError):
        await pairing.pair(signed_in, await signed_in.vehicle(), device=object())


async def test_nobody_there(the_truck, monkeypatch):
    async def none(_):
        import asyncio
        await asyncio.sleep(0)
    monkeypatch.setattr(ble, "find_phone_key", none)
    monkeypatch.setattr(pairing, "FIND_S", 0.05)
    with pytest.raises(RivableError, match="Set Up"):
        await pairing.pair(the_truck.cloud, the_truck.vehicle)


def test_telling_the_vehicle_from_its_advertisement():
    from rivable import Vehicle
    v = Vehicle("1", "Truck", vas_id="0123456789abcdef0123456789abcdef")
    assert pairing.in_setup(v, "Rivian Phone Key", []) and not pairing.in_setup(v, "A speaker", [])
    assert pairing.in_setup(v, None, [ble.vehicle_service_uuid(v.vas_id).upper()])
