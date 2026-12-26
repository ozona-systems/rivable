"""The seam a service plugs into: one Hub per vehicle keeps its state up to date and tells whoever asked. Home Assistant's
integration here and a service of your own both sit on it. docs/integrate.md
"""

import asyncio
import inspect
import logging

from .errors import SignInError
from .truck import Truck

log = logging.getLogger("rivable")


class Hub:
    """async with Hub(cloud, vehicle) as hub: hub.state, hub.on_change(fn), await hub.do("defrost_on")"""

    def __init__(self, cloud, vehicle, topics=(), on_signed_out=None):
        self.truck = Truck(cloud, vehicle)
        self.state = {}                     # {key: reading}, as the vehicle last said it
        self.signed_out = False
        self._topics, self._on_signed_out = tuple(topics), on_signed_out
        self._told, self._task = [], None

    @property
    def vehicle(self):
        return self.truck.vehicle

    def on_change(self, fn):
        """fn(key, reading) each time a reading changes; plain or async. -> call it to stop"""
        self._told.append(fn)
        return lambda: self._told.remove(fn) if fn in self._told else None

    async def start(self):
        if self._task is None or self._task.done():
            self.signed_out = False
            self._task = asyncio.create_task(self._run(), name=f"rivable {self.vehicle.name}")

    async def stop(self):
        t, self._task = self._task, None
        if t is not None:
            t.cancel()
            await asyncio.gather(t, return_exceptions=True)

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, *a):
        await self.stop()

    async def do(self, name, value=None):
        return await self.truck.do(name, value)

    async def _run(self):
        try:
            async for key, x in self.truck.watch(*self._topics):
                if self.state.get(key) != x:
                    self.state[key] = x
                    for fn in list(self._told):
                        await self._call(fn, key, x)
        except SignInError:
            self.signed_out = True
            if self._on_signed_out:
                await self._call(self._on_signed_out)

    @staticmethod
    async def _call(fn, *args):
        """one listener's trouble is its own"""
        try:
            r = fn(*args)
            if inspect.isawaitable(r):
                await r
        except Exception:                   # noqa: BLE001
            log.exception("a listener failed")
