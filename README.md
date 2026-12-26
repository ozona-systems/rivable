<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
    <img src="docs/img/hero-light.svg" width="100%" alt="rivable: tell your Rivian, hear it answer">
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

Talk to your own Rivian over Parallax, the layer Rivian's app uses for its newer commands, and know whether the vehicle did
what you asked. It runs from Python, from the command line, in Home Assistant, or inside a service of your own.

```python
out = await truck.do("charge_limit", 80)
out.done    # True:  the truck did it
            # False: it didn't, and out.why
            # None:  it never said
```

## Why it waits

Rivian's cloud answers "success" the moment it accepts a command, whatever the vehicle then does. rivable waits for the
vehicle's own answer, and tells you when there isn't one.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/answer-dark.svg">
    <img src="docs/img/answer-light.svg" width="100%" alt="A command goes from you to Rivian's cloud, which says success, and on to the vehicle, which wakes up, checks, does it, and says it's complete. Only then is it done.">
  </picture>
</p>

## What's confirmed

> [!NOTE]
> **Early days.** Checked on one vehicle, a Gen 1 R1T on software 2026.46.0. Rivian doesn't publish this API and can change
> it any day.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/coverage-dark.svg">
    <img src="docs/img/coverage-light.svg" width="100%" alt="How many commands and readings are confirmed on a real vehicle, by group. The full list is in docs/coverage.md.">
  </picture>
</p>

[Every command and reading](docs/coverage.md) is listed by name. Have an R1S, a Gen 2 or an R2? A
[vehicle report](CONTRIBUTING.md#vehicle-reports) fills in a circle.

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

`do` tells a script how it went:

| Exit code | It prints | Meaning |
|:-:|---|---|
| `0` | Done | the vehicle said it did it |
| `1` | Not done, and why | the vehicle said no, or the command couldn't be sent |
| `2` | Unknown | the vehicle never said. It may still do it |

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
[home-assistant-rivian](https://github.com/bretterer/home-assistant-rivian) is the Home Assistant integration most owners
want. rivable is smaller: it's for when you need to know a command was done, or want a piece to build on. It pairs over
Bluetooth with rivian-python-client's code, and its tests check every command against it.

## About

<a href="https://ozona.systems">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/ozona-dark.svg">
    <img src="docs/img/ozona-light.svg" width="272" alt="Ozona Systems">
  </picture>
</a>

rivable is built and maintained by [Ozona Systems](https://ozona.systems), a software and hardware research and
development group in Austin, Texas. We use this layer in Outspan, our app for travelers and overlanders.
Write to us at [kyle@ozona.systems](mailto:kyle@ozona.systems).

Rivian is a trademark of Rivian. This project isn't affiliated with or endorsed by Rivian, and works only with your own
vehicle and account.

MIT licensed.
