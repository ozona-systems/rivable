"""The one step that has to happen at the vehicle: it accepts our phone key over Bluetooth. rivian-python-client already does
this well on every Rivian, so this hands over to it: pip install 'rivable[pair]'.
"""

import asyncio
import base64
import platform

from .errors import NotSetUpError, RivableError

FIND_S = 60


def in_setup(vehicle, name, service_uuids):
    """is this Bluetooth advertisement the vehicle, waiting for a key? For a service that does its own scanning"""
    from rivian import ble
    return name == ble.DEVICE_LOCAL_NAME or bool(
        vehicle.vas_id and ble.vehicle_service_uuid(vehicle.vas_id).lower() in {u.lower() for u in service_uuids})


async def pair(cloud, vehicle, device=None):
    """Sit in the vehicle with its screen on Settings > Drivers and Keys, and Set Up pressed on the new key. device: a bleak
    BLEDevice you found yourself, as Home Assistant does"""
    try:
        from rivian import ble
    except ImportError as e:
        raise RivableError("pairing needs Bluetooth support: pip install 'rivable[pair]'") from e
    if not (vehicle.phone and vehicle.public_key and cloud.keys.private_key):
        raise NotSetUpError("add the phone key to the account first")
    if device is None:
        try:
            async with asyncio.timeout(FIND_S):
                while device is None:
                    device = await ble.find_phone_key(vehicle.vas_id)
        except TimeoutError:
            raise RivableError("no vehicle in Set Up nearby: check the screen says it's waiting for the key") from None
    if platform.system() == "Linux" and isinstance(getattr(device, "details", None), dict) and "props" in device.details:
        await ble.set_bluez_pairable(device)
    ok = await ble.pair_phone(device, vehicle.phone.phone_id, vehicle.vas_id, vehicle.public_key,
                              base64.b64encode(cloud.keys.private_key.encode()).decode(), device_model="rivable")
    if not ok:
        raise RivableError("the vehicle didn't take the key: press Set Up on it again, and try once more")
