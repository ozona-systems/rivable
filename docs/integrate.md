# Your own service

rivable is in layers. Take the ones you want.

| Layer | Does | Use it when |
|---|---|---|
| `Hub` | keeps one vehicle's state live, tells you what changed, takes commands | you run all the time |
| `Truck` | one command, one read, or a stream | you run now and then |
| `Cloud` | signs in, lists vehicles, adds and removes the key, signs and sends | you manage accounts |
| `protocol`, `signing`, `decode` | bytes in, bytes out, no network | you have your own transport |

No layer reads a config file, sets up logging or keeps global state. `FileStore` is the only one that touches a disk.

## A Hub

```python
from rivable import Cloud, Hub

async with Cloud(MyVault()) as cloud:
    hub = Hub(cloud, await cloud.vehicle(), topics=["battery", "charging"], on_signed_out=ask_to_sign_in)
    hub.on_change(lambda key, reading: publish(key, reading))
    async with hub:
        out = await hub.do("climate_hold_on")
```

- `hub.state` is the last of each reading. What the vehicle hasn't said isn't there.
- `on_change` takes a plain or async function, and returns one that stops it. An error in yours is logged and goes no further.
- It reconnects by itself, waiting longer each time it fails.
- When the session ends it stops, sets `signed_out` and calls `on_signed_out`. Sign in again, then `await hub.start()`.

[examples/service.py](../examples/service.py) is a whole one: the state and commands over HTTP, in about 50 lines.

## Your own storage

`Keys` holds the session and the phone key. A store is two plain methods:

```python
from rivable import Keys

class MyVault:
    def load(self):
        return Keys.from_dict(vault.get("rivian"))      # or None, the first time

    def save(self, keys):
        vault.put("rivian", keys.to_dict())             # all of it is secret
```

`Keys` prints without its contents, so it's safe in a log.

## Saying what happened

`do` returns an `Outcome`. Show all three:

| `done` | Say |
|---|---|
| `True` | done |
| `False` | it didn't, and `why` |
| `None` | it hasn't confirmed. **Not** "failed": it may still do it |

Raised instead, when nothing was sent: `NotSupportedError`, `NotSetUpError`, `SignInError`, `RefusedError`, and `ValueError` for
a value the vehicle wouldn't take. The rest are all `RivableError`.

Commands with `opens` set unlock, open or move something. Make sure a person asked for it:

```python
if COMMANDS[name].opens and not person_said_yes:
    ...
```

## Several people, several vehicles

One `Cloud` per account, one `Hub` per vehicle. Pass your own `aiohttp` session to share it: `Cloud(store, session)`. It stays
yours to close.

## Adding a command or a reading

Add it to `catalog.py`, with a reader in `decode.py` if it's a reading, then run
`python -m rivable.coverage docs/coverage.md`. The command line, the checks and the docs follow from there.
