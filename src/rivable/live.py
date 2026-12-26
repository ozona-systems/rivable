"""The live line: a websocket that carries the vehicle's topics, and its answers to commands."""

import asyncio
import json
import uuid

import aiohttp

from . import protocol
from .errors import RefusedError, RivableError, SignInError

URL = "wss://api.rivian.com/gql-consumer-subscriptions/graphql"
CLIENT = {"client-name": "com.rivian.ios.consumer-apollo-ios", "client-version": "1.13.0-1494"}
ACK_S = 5
PING_S = 20
TOO_MANY = 1013


class Line:
    """async with Line(cloud, vehicle) as line: open, and introduced"""

    def __init__(self, cloud, vehicle):
        self.cloud, self.vehicle, self.ws = cloud, vehicle, None
        self.asked = {}                 # subscription id -> a command's id, or None for topics

    async def __aenter__(self):
        k = self.cloud.keys
        if not k.user_session:
            raise SignInError("sign in first")
        try:
            self.ws = await self.cloud.session.ws_connect(
                URL, protocols=("graphql-transport-ws",), heartbeat=PING_S, headers={
                    "User-Agent": "okhttp/4.12.0", "csrf-token": k.csrf, "a-sess": k.app_session, "u-sess": k.user_session})
        except (aiohttp.ClientError, TimeoutError) as e:
            raise RivableError(f"couldn't open the live line ({type(e).__name__})") from e
        try:
            await self.ws.send_json({"type": "connection_init", "payload": {
                **CLIENT, "dc-cid": f"m-ios-{uuid.uuid4()}", "u-sess": k.user_session}})
            try:
                async with asyncio.timeout(ACK_S):
                    while (await self._next()).get("type") != "connection_ack":
                        pass
            except TimeoutError:                # some of Rivian's gateways never say it, and work all the same
                pass
        except BaseException:
            await self.ws.close()
            raise
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def _next(self):
        """the next message, with pings answered"""
        while True:
            m = await self.ws.receive()
            if m.type in (aiohttp.WSMsgType.CLOSE, aiohttp.WSMsgType.CLOSING, aiohttp.WSMsgType.CLOSED,
                          aiohttp.WSMsgType.ERROR):
                if self.ws.close_code in (4401, 4403):
                    raise SignInError("the session has ended: sign in again")
                if self.ws.close_code == TOO_MANY:
                    raise RefusedError("Rivian is limiting how often we connect: wait ten minutes", "RATE_LIMITED")
                raise RivableError(f"the live line closed ({self.ws.close_code})")
            if m.type != aiohttp.WSMsgType.TEXT:
                continue
            d = json.loads(m.data)
            if d.get("type") == "ping":
                await self.ws.send_json({"type": "pong"})
                continue
            if d.get("type") == "connection_error":
                raise SignInError("Rivian turned the live line down: sign in again")
            return d

    async def _ask(self, operation, query, variables, of=None):
        sid = str(uuid.uuid4())
        self.asked[sid] = of
        await self.ws.send_json({"id": sid, "type": "subscribe", "payload": {
            "operationName": operation, "query": query, "variables": {"vehicleId": self.vehicle.id, **variables}}})

    async def listen(self, topics):
        await self._ask("ParallaxMessages", protocol.MESSAGES, {"rvms": list(topics)})

    async def follow(self, command_id):
        """ask for the vehicle's answer to a command. Before it's sent: one that comes sooner is lost"""
        await self._ask("vehicleCommandStatePx", protocol.STATE, {"commandId": str(command_id)}, of=str(command_id))

    async def heard(self):
        """what comes: ("topic", name, payload) and ("answer", command id, {progress, status, error})"""
        while True:
            m = await self._next()
            kind, sid = m.get("type"), m.get("id")
            if kind == "error":
                raise RivableError(f"Rivian ended a subscription: {json.dumps(m.get('payload'))[:200]}")
            if kind != "next" or sid not in self.asked:
                continue
            d = (m.get("payload") or {}).get("data") or {}
            if d.get("parallaxMessages"):
                yield "topic", d["parallaxMessages"].get("rvm"), d["parallaxMessages"].get("payload")
            elif d.get("vehicleCommandStatePx"):
                got = protocol.answer(d["vehicleCommandStatePx"].get("payload"))
                if got:
                    yield "answer", self.asked[sid], got
