"""A stand-in for Rivian's gateway and one vehicle: real HTTP, a real websocket, and it checks signatures as a truck would."""

import base64
import hashlib
import hmac
import json

from aiohttp import web

from rivable import protocol as p
from rivable.signing import new_phone_key, shared_key

VEHICLE = "01-1"
ALL = ("PET_COMFORT_CONTROL", "CLM_HOLD", "PVS_COMF_CMD", "PVS_ENRG_CMD", "PVS_BD_CMD", "PVS_SEC_CMD")


def answer(progress=4, status=1, error=None):
    r = p._i(1, status) + (p._b(2, p._i(1, 7) + p._b(2, error.encode())) if error else b"")
    return base64.b64encode(p._i(3, progress) + (p._b(5, r) if progress == 4 else b"")).decode()


class FakeRivian:
    def __init__(self):
        self.pem, self.pub = new_phone_key()        # the vehicle's own key
        self.code = None                            # set: signing in asks for it
        self.phones = {}                            # public hex -> identity
        self.paired = set()
        self.features = list(ALL)
        self.said = {}                              # topic -> payload b64, sent on subscribing
        self.answers = [answer(1), answer(3), answer()]
        self.sent = []                              # (topic, body) that arrived, signed right
        self.order = []
        self.drop_after_send = self.drop_once = self.refuse_send = self.expired = self.no_ack = self.too_many = False
        self.connections = 0
        self.sockets = {}                           # command id -> (ws, subscription id)

    def app(self):
        a = web.Application()
        a.router.add_post("/graphql", self.graphql)
        a.router.add_get("/live", self.live)
        return a

    @staticmethod
    def error(message, code, reason=None):
        return web.json_response({"errors": [{"message": message, "extensions": {"code": code, "reason": reason}}]})

    async def graphql(self, r):
        d = await r.json()
        op, v = d["operationName"], d["variables"]
        if op not in ("CreateCSRFToken", "Login", "LoginWithOTP") and (self.expired or r.headers.get("U-Sess") != "user"):
            return self.error("no session", "UNAUTHENTICATED")
        return await getattr(self, op)(v)

    def ok(self, **d):
        return web.json_response({"data": d})

    async def CreateCSRFToken(self, v):
        return self.ok(createCsrfToken={"csrfToken": "c", "appSessionToken": "a"})

    async def Login(self, v):
        if v["password"] != "right":
            return self.error("Bad password", "BAD_CURRENT_PASSWORD")
        return self.ok(login={"otpToken": "t"} if self.code else {"userSessionToken": "user"})

    async def LoginWithOTP(self, v):
        if v["otpCode"] != self.code or v["otpToken"] != "t":
            return self.error("Bad code", "BAD_USER_INPUT", "INVALID_OTP")
        return self.ok(loginWithOTPV2={"userSessionToken": "user"})

    async def getUserInfo(self, v):
        return self.ok(currentUser={"id": "u", "vehicles": [{
            "id": VEHICLE, "name": "Truck", "vas": {"vasVehicleId": "vas", "vehiclePublicKey": self.pub},
            "vehicle": {"model": "R1T", "modelYear": 2022, "vehicleState": {"supportedFeatures": [
                {"name": f, "status": "AVAILABLE"} for f in self.features]}}}],
            "enrolledPhones": [{"vas": {"vasPhoneId": "ph", "publicKey": k.upper()},
                                "enrolled": [{"vehicleId": "other", "identityId": "wrong"},
                                             {"vehicleId": VEHICLE, "identityId": i}]} for k, i in self.phones.items()]})

    async def EnrollPhone(self, v):
        a = v["attrs"]
        assert (a["userId"], a["vehicleId"]) == ("u", VEHICLE)
        self.phones[a["publicKey"]] = f"identity-{len(self.phones)}"
        return self.ok(enrollPhone={"success": True})

    async def DisenrollPhone(self, v):
        self.phones = {k: i for k, i in self.phones.items() if i != v["attrs"]["enrollmentId"]}
        return self.ok(disenrollPhone={"success": True})

    async def DriversAndKeys(self, v):
        return self.ok(getVehicle={"invitedUsers": [{}, {"devices": [
            {"mappedIdentityId": i, "isPaired": i in self.paired} for i in self.phones.values()]}]})

    async def SendRemoteCommand(self, v):
        if self.refuse_send:
            return self.error("Not for you", "FORBIDDEN")
        env = p.fields(base64.b64decode(v["parallaxPayloadB64"]))
        raw = p.fields(env[10][-1])[2][-1]
        op, sec = p.fields(raw), p.fields(env[17][-1])
        identity = sec[2][-1].decode()
        phone = next(k for k, i in self.phones.items() if i == identity)
        mac = p.fields(sec[1][-1])[2][-1]
        assert hmac.compare_digest(mac, hmac.new(shared_key(self.pem, phone), raw, hashlib.sha256).digest())
        assert op[1][-1].decode() == v["model"] and op[7][-1].decode() == VEHICLE and op[3][-1] == env[16][-1]
        self.sent.append((v["model"], (op.get(4) or [b""])[-1]))
        self.order.append("sent")
        cid = __import__("uuid").UUID(bytes=op[3][-1])
        ws, sid = self.sockets[str(cid)]
        if self.drop_after_send:
            await ws.close()
        else:
            for x in self.answers:
                await ws.send_json({"id": sid, "type": "next", "payload": {"data": {"vehicleCommandStatePx": {"payload": x}}}})
        return self.ok(sendParallaxPayload={"success": True})

    async def live(self, r):
        ws = web.WebSocketResponse(protocols=("graphql-transport-ws",))
        await ws.prepare(r)
        self.connections += 1
        async for m in ws:
            d = json.loads(m.data)
            if d["type"] == "connection_init":
                if self.expired:
                    await ws.close(code=4401)
                elif self.too_many:
                    await ws.close(code=1013)
                elif not self.no_ack:
                    await ws.send_json({"type": "connection_ack"})
                    await ws.send_json({"type": "ping"})
            elif d["type"] == "subscribe":
                v = d["payload"]["variables"]
                if "commandId" in v:
                    self.sockets[v["commandId"]] = (ws, d["id"])
                    self.order.append("asked")
                    continue
                for topic, x in self.said.items():
                    if topic in v["rvms"]:
                        await ws.send_json({"id": d["id"], "type": "next", "payload": {"data": {
                            "parallaxMessages": {"rvm": topic, "payload": x, "timestamp": "0"}}}})
                if self.drop_once:
                    self.drop_once = False
                    await ws.close()
        return ws
