# rivable: read this first

A Python library for your own Rivian over Parallax. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules and how to run the tests.

| | |
|---|---|
| `src/rivable/catalog.py` | every command and reading, and whether it's confirmed. The docs and the command line come from it |
| `src/rivable/protocol.py`, `signing.py`, `decode.py` | the bytes, with no network |
| `src/rivable/cloud.py`, `live.py`, `pairing.py` | Rivian's gateway, the live line, Bluetooth |
| `src/rivable/truck.py`, `hub.py` | what people use: one vehicle, and one vehicle kept live |
| `custom_components/rivable/` | Home Assistant, on `Hub` |
| `docs/parallax.md`, `docs/coverage.md` | how the API works, and what's covered |

- Never code from Rivian's app. Topics, field numbers and what they mean only.
- After changing the catalog: `python -m rivable.coverage docs/coverage.md`, then `python docs/img/draw.py`.
- Nothing is "confirmed" until a real vehicle said so. Docs are short and plain.
- A release: the version in `src/rivable/__init__.py` and twice in the Home Assistant `manifest.json`, a CHANGELOG entry, then
  a GitHub release tagged `v<version>`. That publishes to PyPI.
