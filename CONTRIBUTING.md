# Contributing

Thanks for helping. Two kinds of contribution move this project most.

## Vehicle reports

We have one vehicle, a Gen 1 R1T. If you try something [coverage](docs/coverage.md) lists as untested, open an issue with the
"Vehicle report" template and say what happened, whether or not it worked. Field charging, the R1S, Gen 2 and R2 matter most.

Leave out your VIN, your vehicle id, where it's parked, and anything from `keys.json`.

## Code

```sh
git clone https://github.com/ozona-systems/rivable
cd rivable
python -m venv .venv && . .venv/bin/activate
pip install -e '.[test]'
pytest
ruff check .
```

The Home Assistant tests need Python 3.13 and an environment of their own:

```sh
pip install -e '.[ha,pair]'
pytest tests/ha -o norecursedirs=
```

- Tests run against a stand-in for Rivian (`tests/fake_rivian.py`). Nothing in them reaches Rivian or a vehicle.
- A command is **confirmed** only when a real vehicle has said it did it. Say which, and its software version.
- Send only what the Rivian app itself sends. No guessed topics, and no trying values to see what happens.
- Don't add code copied from Rivian's app. Topics, field numbers and what they mean are fine.
- Keep it free of any one service's assumptions: no config files, no global state, no logging setup.
- The tables in `docs/coverage.md` are written from the catalog: `python -m rivable.coverage docs/coverage.md`.
  So is its picture: `python docs/img/draw.py`.

Commit subjects start with a type: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, `ci:`.
