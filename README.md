<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
    <img src="docs/img/hero-light.svg" width="100%" alt="rivable, a Python library and CLI for your Rivian">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/ozona-systems/rivable/actions/workflows/test.yml"><img src="https://github.com/ozona-systems/rivable/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-5f3157" alt="Python 3.11 or newer">
  <a href="docs/home-assistant.md"><img src="https://img.shields.io/badge/Home_Assistant-HACS-c4607a" alt="Home Assistant, through HACS"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8a4568" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#set-up">Set up</a> ·
  <a href="#command-line">Command line</a> ·
  <a href="#python">Python</a> ·
  <a href="docs/home-assistant.md">Home Assistant</a> ·
  <a href="#documentation">Docs</a>
</p>

# rivable

Control and monitor your Rivian from Python, the command line or Home Assistant. Set the charge limit, hold the cabin
temperature, run the defroster, or check which doors are locked. After each command, rivable reports what the vehicle said.

It uses Parallax, the protocol behind the newer controls in Rivian's own app.

```python
out = await truck.do("charge_limit", 80)
out.done    # True:  the truck did it
            # False: it didn't, and out.why
            # None:  it never said
```

## Answers from the vehicle

Rivian's servers return `success` as soon as they accept a command, before the vehicle has done anything. rivable stays
connected until the vehicle reports back. If no answer comes, `done` is `None`.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/answer-dark.svg">
    <img src="docs/img/answer-light.svg" width="100%" alt="A command goes from you to Rivian's cloud, which says success, and on to the vehicle, which wakes up, checks, does it, and reports that it's complete. rivable waits for that report.">
  </picture>
</p>

## Supported commands and readings

> [!NOTE]
> Tested so far on one truck, a Gen 1 R1T running 2026.46.0. This is an unofficial API, and Rivian can change it without
> notice.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/coverage-dark.svg">
    <img src="docs/img/coverage-light.svg" width="100%" alt="How many commands and readings are confirmed on a vehicle, by group. The full list is in docs/coverage.md.">
  </picture>
</p>

See the [full list](docs/coverage.md). If you drive an R1S, a Gen 2 or an R2, a
[vehicle report](CONTRIBUTING.md#vehicle-reports) would help a lot.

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

You can read vehicle data after `login`. Commands also need the phone key. The [setup guide](docs/setup.md) covers pairing
and how to remove everything later.

## Command line

```sh
rivable status                  # the latest from the vehicle
rivable status battery charging
rivable watch                   # live readings, one JSON line each
rivable commands                # list every command
rivable do charge_limit 80
rivable do unlock --yes         # required for anything that unlocks, opens or moves
```

Exit codes for `do`:

| Code | Prints | Meaning |
|:-:|---|---|
| `0` | Done | the vehicle confirmed it |
| `1` | Not done, and why | the vehicle refused, or the command couldn't be sent |
| `2` | Unknown | no answer from the vehicle, which may still act on it |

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

The [Home Assistant integration](docs/home-assistant.md) installs through HACS. Its switches change once the vehicle has
confirmed.

To build rivable into [your own service](docs/integrate.md), use `Hub`. It keeps a live connection to one vehicle, calls your
code when something changes, and sends commands. You choose where the keys are stored. The Home Assistant integration runs on
it too.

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
[home-assistant-rivian](https://github.com/bretterer/home-assistant-rivian) is the Home Assistant integration most owners
want. rivable is a smaller library focused on confirmed commands. It uses rivian-python-client for Bluetooth pairing, and
its tests check every command against it.

## About

<a href="https://ozona.systems">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/ozona-dark.svg">
    <img src="docs/img/ozona-light.svg" width="272" alt="Ozona Systems">
  </picture>
</a>

rivable is built and maintained by [Ozona Systems](https://ozona.systems), a software and hardware research and
development group in Austin, Texas. We use this layer in Outspan, our app for travelers and overlanders.
Questions: [kyle@ozona.systems](mailto:kyle@ozona.systems).

Rivian is a trademark of Rivian. This project isn't affiliated with or endorsed by Rivian, and works only with your own
vehicle and account.

MIT licensed.
