# rivable

Talk to your own Rivian over Parallax, the layer Rivian's app uses for its newer commands, and know whether the vehicle did
what you asked. It runs from Python, from the command line, in Home Assistant, or inside a service of your own.

> **Status: early.** Checked on one vehicle, a Gen 1 R1T on software 2026.46.0. [What it covers](docs/coverage.md) says
> which commands have been done on it and which haven't. Rivian doesn't publish this API and can change it any day.

```python
out = await truck.do("charge_limit", 80)
out.done    # True: the truck said it did it. False: it said it didn't, and out.why. None: it never said
```

Rivian's cloud answers "success" the moment it accepts a command, whatever the vehicle then does. rivable waits for the
vehicle's own answer, and tells you when there isn't one.

## Install

```sh
pip install rivable             # add [pair] for the one step that needs Bluetooth: pip install 'rivable[pair]'
```

Python 3.11 or newer.

## Set up

```sh
rivable login                   # your Rivian account, and the code it sends you
rivable setup                   # adds a phone key, then pairs it. Do this one sitting in the vehicle
rivable vehicles
```

Reading only needs `login`. Commands need the phone key. [Setting up](docs/setup.md) has the details, and how to undo it.

## Command line

```sh
rivable status                  # everything the vehicle last said
rivable status battery charging
rivable watch                   # every reading as it comes, one JSON line each
rivable commands                # what it can be told
rivable do charge_limit 80
rivable do unlock --yes         # what unlocks, opens or moves something wants a yes
```

`do` exits 0 when it's done, 1 when it isn't, and 2 when the vehicle never said.

## Python

```python
import asyncio
from rivable import Cloud, FileStore, Truck

async def main():
    async with Cloud(FileStore()) as cloud:             # what rivable login saved
        truck = Truck(cloud, await cloud.vehicle())
        print(await truck.read("battery", "charging"))
        out = await truck.do("defrost_on")
        print("done" if out else out.why)

asyncio.run(main())
```

## Home Assistant, or your own service

[Home Assistant](docs/home-assistant.md): an integration, installed through HACS. Its switches turn when the vehicle says
so, not when they're pressed.

[Your own service](docs/integrate.md): a `Hub` keeps one vehicle's state live, calls you when something changes, and takes
commands. Bring your own storage for the keys. The Home Assistant integration is built on the same `Hub`.

## Documentation

| | |
|---|---|
| [What it covers](docs/coverage.md) | every command and reading, and what's confirmed |
| [How the API works](docs/parallax.md) | signing in, keys, commands, answers and topics, down to the bytes |
| [Field charging and outlets](docs/field-charging.md) | what can be read, and what can't be switched |
| [Setting up](docs/setup.md) | the account, the phone key, pairing, and removing it all |
| [Home Assistant](docs/home-assistant.md) | installing it, and its entities |
| [Your own service](docs/integrate.md) | building on it |

## Other projects

[rivian-python-client](https://github.com/bretterer/rivian-python-client) is the fuller client: it covers more of Rivian's
API, on more vehicles, and has Parallax commands too.
[home-assistant-rivian](https://github.com/bretterer/home-assistant-rivian) is the Home Assistant integration most owners want. rivable is smaller: it's for when you need to know a command was done,
or want a piece to build on. It pairs over Bluetooth with rivian-python-client's code, and its tests check every command
against it.

## About

rivable is built and maintained by [Ozona Systems](https://ozona.systems), a software and hardware research and
development group in Austin, Texas. We use this layer in Outspan, our app for travelers and overlanders.

Rivian is a trademark of Rivian. This project isn't affiliated with or endorsed by Rivian, and works only with your own
vehicle and account.

MIT licensed.
