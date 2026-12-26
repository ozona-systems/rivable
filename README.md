# rivable

[![test](https://github.com/ozona-systems/rivable/actions/workflows/test.yml/badge.svg)](https://github.com/ozona-systems/rivable/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/rivable.svg)](https://pypi.org/project/rivable/)
[![Python](https://img.shields.io/pypi/pyversions/rivable.svg)](https://pypi.org/project/rivable/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A small Python client for the **Parallax** layer of the Rivian API — the signed messages the Rivian app uses to send a
command to your own R1T/R1S and read the truck's own answer.

It covers the newer commands the older `sendVehicleCommand` libraries don't — Pet Comfort, climate hold, defrost, the
charge limit — plus the parked-energy and charging readings. It's for your own vehicle, with your own enrolled phone
key, the same footing as [rivian-python-client](https://github.com/the-mace/rivian-python-api) and the
[Home Assistant Rivian integration](https://github.com/the-mace/rivian-ha).

## Why

Rivian's cloud accepts a command and returns `success` before the truck has done anything. rivable builds the signed
message, and reads the **truck's own reply** on the command-state channel, so "done" means the vehicle did it — not that
the request was accepted.

## Install

```sh
pip install rivable
```

## Quickstart

```python
import time, rivable

# Once: make a keypair, enroll the public hex as a phone key on your account, keep the PEM.
pem, pub = rivable.new_phone_key()

# Per truck: the HMAC key. vehicle_public_hex and identity_id come from your account (getUserInfo / vas).
key = rivable.shared_key(pem, vehicle_public_hex)

# Build and sign a command.
payload = rivable.signed("defrost_on", vehicle_id, identity_id, key, time.time())

# The charge limit carries a value (50–100%).
payload = rivable.envelope(rivable.LIMIT, rivable.limit(80), vehicle_id, identity_id, key, time.time())

# Send `payload` with the SendRemoteCommand mutation (rivable.SEND) on your authenticated session.
# Subscribe to vehicleCommandStatePx (rivable.STATE) FIRST, then read the truck's word:
verdict = rivable.answer(state_payload_b64)   # {"progress", "status", "error"} — only complete + success is done
```

rivable handles the Parallax command layer, not account login. Pair it with rivian-python-client for the session.

## Commands

| name | what it does |
|---|---|
| `pet_comfort_on` / `pet_comfort_off` | Pet Comfort |
| `climate_hold_on` / `climate_hold_off` | Rivian's own climate hold |
| `defrost_on` / `defrost_off` | defrost / defog |
| `charge_limit` | set the charge limit, 50–100% |

Reads: `parked()` (where the energy went while parked), the charging-power helpers, and `answer()` for a command's
result. The full command and state surface, message schemas, and the signing scheme are in
**[docs/PROTOCOL.md](docs/PROTOCOL.md)**.

## Scope

Observed on a Gen 1 R1T. Media control and Camp/outlet switching are **not** vehicle commands — the app exposes them
only as reads, so rivable can't send them (see the protocol doc). Honk is refused for an enrolled key.

## Related

- [rivian-python-client](https://github.com/the-mace/rivian-python-api) — account login and the classic command set
- [Home Assistant Rivian](https://github.com/the-mace/rivian-ha) — the integration most owners already run

## Contributing

Issues and pull requests welcome. `pip install -e . pytest && python -m pytest -q` before a PR; CI runs the suite on
3.10–3.13.

## License

MIT — see [LICENSE](LICENSE).
