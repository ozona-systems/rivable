"""One vehicle: do something and hear whether it was done, read a topic, watch them all."""

import asyncio
import logging
import uuid
from dataclasses import dataclass

from .catalog import COMMANDS, TOPICS
from .decode import decode
from .errors import NotSupportedError, RefusedError, SignInError
from .live import Line

log = logging.getLogger("rivable")
DO_S = 45                       # a sleeping vehicle is woken first
READ_S = 15
RETRY_S = (1, 2, 5, 15, 60)     # after a dropped line, longer each time it fails to come back
_BY_KEY = {t.key: t for t in TOPICS.values()}


@dataclass(frozen=True)
class Outcome:
    """done: True, the vehicle said it did it. False, it said it didn't, and why. None, it never said: it may still do it"""
    command: str
    done: bool | None
    why: str = ""

    def __bool__(self):
        return self.done is True


def outcome(name, got):
    """an answer -> the Outcome, None while it's still going"""
    if got["error"] or got["status"] in ("failed", "invalid_request", "not_supported"):
        return Outcome(name, False, got["error"] or got["status"].replace("_", " "))
    if got["progress"] != "complete":
        return None
    if got["status"] == "success":
        return Outcome(name, True)
    return Outcome(name, None, f"the vehicle answered {got['status'] or 'nothing'}")


def _topics(names):
    """by key ("battery") or by Rivian's own name; all of them when none are given"""
    unknown = [n for n in names if n not in _BY_KEY and n not in TOPICS]
    if unknown:
        raise ValueError(f"no topic called {', '.join(unknown)}. There's " + ", ".join(_BY_KEY))
    return [_BY_KEY[n] if n in _BY_KEY else TOPICS[n] for n in names] or list(TOPICS.values())


class Truck:
    def __init__(self, cloud, vehicle):
        self.cloud, self.vehicle = cloud, vehicle

    def can(self, name):
        """does Rivian list this vehicle as able to take this command?"""
        return self.vehicle.can(COMMANDS[name].feature)

    async def do(self, name, value=None, timeout=DO_S):
        """send one command and wait for the vehicle's own answer -> Outcome. Raises when it never went out"""
        c = COMMANDS.get(name)
        if c is None:
            raise ValueError(f"no command called {name}")
        body = c.message(value)
        if not self.can(name):
            raise NotSupportedError(f"{self.vehicle.name} isn't listed as able to do that ({c.feature})")
        cid = uuid.uuid4()
        async with Line(self.cloud, self.vehicle) as line:
            await line.follow(cid)
            await self.cloud.send(self.vehicle, c.topic, body, cid)
            try:
                async with asyncio.timeout(timeout):
                    async for kind, which, got in line.heard():
                        if kind == "answer" and which == str(cid):
                            out = outcome(name, got)
                            if out is not None:
                                return out
            except TimeoutError:
                pass
            except Exception as e:                  # it's on its way: a dropped line can't take that back
                log.debug("lost the line after sending %s: %s", name, e)
        return Outcome(name, None, "the vehicle never answered")

    async def read(self, *names, timeout=READ_S):
        """what the vehicle last said -> {key: reading}. Doesn't wake it; what it hasn't said is left out"""
        want = _topics(names)
        got = {}
        async with Line(self.cloud, self.vehicle) as line:
            await line.listen([t.name for t in want])
            try:
                async with asyncio.timeout(timeout):
                    async for kind, topic, payload in line.heard():
                        if kind == "topic":
                            self._take(got, topic, payload)
                            if len(got) == len(want):
                                break
            except TimeoutError:
                pass
        return got

    async def watch(self, *names):
        """every reading as it comes, (key, reading), for as long as you listen. Reconnects by itself; a session that has
        ended is raised, since only signing in again mends it"""
        want = [t.name for t in _topics(names)]
        fails = 0
        while True:
            try:
                async with Line(self.cloud, self.vehicle) as line:
                    await line.listen(want)
                    async for kind, topic, payload in line.heard():
                        one = {}
                        if kind == "topic" and self._take(one, topic, payload):
                            fails = 0
                            for x in one.items():
                                yield x
            except SignInError:
                raise
            except RefusedError as e:               # connecting too often: straight to the longest wait
                log.debug("%s", e)
                fails = len(RETRY_S)
            except Exception as e:                  # noqa: BLE001 - whatever dropped it, the answer is to come back
                log.debug("the live line dropped: %s", e)
            await asyncio.sleep(RETRY_S[min(fails, len(RETRY_S) - 1)])
            fails += 1

    @staticmethod
    def _take(got, topic, payload):
        try:
            x = decode(topic, payload)
        except ValueError as e:
            log.debug("%s", e)
            return False
        if x is None:
            return False
        got[TOPICS[topic].key] = x
        return True
