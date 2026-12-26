# rivable

A Python client for the **Parallax** layer of the Rivian API — the signed messages the Rivian app uses to send a
command to your own R1T/R1S and read the truck's own answer. It covers the newer commands the older
`sendVehicleCommand` libraries don't: Pet Comfort, climate hold, defrost, and the charge limit, plus the parked-energy
and charging readings.

rivable is for your own vehicle, with your own enrolled phone key — the same footing as
[rivian-python-client](https://github.com/the-mace/rivian-python-api) and the Home Assistant Rivian integration. It
handles the Parallax command layer; for account login, pair it with one of those.

## Install

```
pip install rivable
```

## Use

```python
import time, rivable

# once: make a keypair, enroll the public hex as a phone key on your account, keep the PEM
pem, pub = rivable.new_phone_key()

# per truck: the derived HMAC key (vehicle_public_hex + identity_id come from your account's getUserInfo/vas)
key = rivable.shared_key(pem, vehicle_public_hex)

# build + sign a command
payload = rivable.signed("defrost_on", vehicle_id, identity_id, key, time.time())

# the charge limit carries a value
payload = rivable.envelope(rivable.LIMIT, rivable.limit(80), vehicle_id, identity_id, key, time.time())

# send `payload` through the SendRemoteCommand mutation (rivable.SEND) on your authenticated session,
# subscribe to vehicleCommandStatePx (rivable.STATE) FIRST, then read the truck's word:
verdict = rivable.answer(state_payload_b64)   # {"progress", "status", "error"} — only complete+success is done
```

## The commands

`pet_comfort_on/off`, `climate_hold_on/off`, `defrost_on/off`, and `charge_limit` (50–100%). Reads: parked energy,
charging power. The truck's answer is the truth — the mutation returning `success` only means Rivian's cloud took it.

Full command and state surface, message schemas, and the signing scheme: **[docs/PROTOCOL.md](docs/PROTOCOL.md)**.

Observed on a Gen 1 R1T. Media control and Camp/outlet switching are **not** vehicle commands — the app exposes them
only as reads; see the protocol doc.

## License

MIT
