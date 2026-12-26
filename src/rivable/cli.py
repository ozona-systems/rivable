"""The command line. rivable --help"""

import argparse
import asyncio
import getpass
import json
import sys

from . import FileStore, NotSetUpError, RivableError, Truck, __version__
from .catalog import COMMANDS, CONFIRMED, TOPICS
from .cloud import Cloud


async def _login(cloud, a):
    email = a.email or input("Email: ")
    if not await cloud.sign_in(email, getpass.getpass("Password: ")):
        await cloud.enter_code(input("Code Rivian sent you: "))
    print("Signed in.")


async def _vehicles(cloud, a):
    for v in await cloud.vehicles():
        key = "no phone key" if not v.phone else {True: "paired", False: "key added, not paired"}.get(
            await cloud.paired(v), "key added, pairing unknown")
        print(f"{v.name}  {v.year or ''} {v.model}  {key}")


async def _setup(cloud, a):
    v = await cloud.add_key(await cloud.vehicle(a.vehicle))
    print(f"Added the phone key to your account for {v.name}.")
    if await cloud.paired(v):
        print("It's already paired.")
        return
    if a.no_pair:
        return
    from .pairing import pair
    print("Now sit in the vehicle. On its screen: Settings > Drivers and Keys, find rivable, press Set Up.")
    print("Looking for it...")
    await pair(cloud, v)
    print("Paired.")


async def _status(cloud, a):
    got = await Truck(cloud, await cloud.vehicle(a.vehicle)).read(*a.topics)
    print(json.dumps(got, indent=2) if got else "Nothing heard. The vehicle may be asleep.")


async def _watch(cloud, a):
    async for key, x in Truck(cloud, await cloud.vehicle(a.vehicle)).watch(*a.topics):
        print(json.dumps({key: x}), flush=True)


async def _do(cloud, a):
    c = COMMANDS.get(a.command)
    if c is None:
        raise ValueError(f"no command called {a.command}: see rivable commands")
    if c.opens and not a.yes:
        raise ValueError(f"{a.command} unlocks or moves something. Look around it, then add --yes")
    out = await Truck(cloud, await cloud.vehicle(a.vehicle)).do(a.command, a.value)
    print({True: "Done.", False: f"Not done: {out.why}.", None: f"Unknown: {out.why}. It may still do it."}[out.done])
    return {True: 0, False: 1, None: 2}[out.done]


async def _logout(cloud, a):
    if cloud.keys.private_key:
        for v in await cloud.vehicles():
            if v.phone:
                await cloud.remove_key(v)
                print(f"Removed the phone key for {v.name}.")
    cloud.store.path.unlink(missing_ok=True)
    print("Signed out.")


def _commands(_):
    for c in COMMANDS.values():
        print(f"{c.name:24} {c.does}{f' ({c.value})' if c.value else ''}{'' if c.status == CONFIRMED else '  [untested]'}")


def parser():
    p = argparse.ArgumentParser(prog="rivable", description="Talk to your own Rivian, and know whether it did what you asked.")
    p.add_argument("--version", action="version", version=f"rivable {__version__}")
    p.add_argument("--vehicle", help="its name or id, when there are several")
    p.add_argument("--keys", help="where the session and phone key are kept")
    s = p.add_subparsers(dest="what", required=True)
    x = s.add_parser("login", help="sign in to your Rivian account")
    x.add_argument("--email")
    s.add_parser("vehicles", help="the vehicles on the account, and whether each is paired")
    x = s.add_parser("setup", help="add a phone key and pair it with the vehicle")
    x.add_argument("--no-pair", action="store_true", help="only add it to the account")
    keys = ", ".join(t.key for t in TOPICS.values())
    for name, text in (("status", "what the vehicle last said"), ("watch", "every reading as it comes, one JSON line each")):
        s.add_parser(name, help=text).add_argument("topics", nargs="*", metavar="topic", help=keys)
    s.add_parser("commands", help="every command there is")
    x = s.add_parser("do", help="send a command, and wait for the vehicle's answer")
    x.add_argument("command")
    x.add_argument("value", nargs="?")
    x.add_argument("--yes", action="store_true", help="for the ones that unlock, open or move something")
    s.add_parser("logout", help="remove the phone key and forget the session")
    return p


async def run(a, cloud=None):
    go = {"login": _login, "vehicles": _vehicles, "setup": _setup, "status": _status, "watch": _watch, "do": _do,
          "logout": _logout}[a.what]
    async with cloud or Cloud(FileStore(a.keys)) as c:
        return await go(c, a) or 0


def main(argv=None):
    a = parser().parse_args(argv)
    if a.what == "commands":
        return _commands(a)
    try:
        return asyncio.run(run(a))
    except NotSetUpError as e:
        print(f"{e}. rivable setup does both.", file=sys.stderr)
    except (RivableError, ValueError) as e:
        print(e, file=sys.stderr)
    except KeyboardInterrupt:
        return 130
    return 1


if __name__ == "__main__":
    sys.exit(main())
