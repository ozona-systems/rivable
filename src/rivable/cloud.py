"""Rivian's gateway: signing in, the vehicles on the account, the phone key, and handing over a signed command."""

import json
import time
import uuid
from dataclasses import dataclass, field

import aiohttp

from . import protocol
from .errors import NotSetUpError, RefusedError, RivableError, SignInError
from .signing import new_phone_key, public_hex, shared_key
from .store import Keys, MemoryStore

GATEWAY = "https://rivian.com/api/gql/gateway/graphql"
HEADERS = {"User-Agent": "okhttp/4.12.0", "Accept": "application/json",
           "Apollographql-Client-Name": "com.rivian.android.consumer"}
TIMEOUT_S = 20
DEVICE_TYPE, DEVICE_NAME = "rivable", "rivable"

_CSRF = "mutation CreateCSRFToken { createCsrfToken { __typename csrfToken appSessionToken } }"
_LOGIN = ("mutation Login($email: String!, $password: String!) { login(email: $email, password: $password) { __typename "
          "... on MobileLoginResponse { userSessionToken } ... on MobileMFALoginResponse { otpToken } } }")
_CODE = ("mutation LoginWithOTP($email: String!, $otpCode: String!, $otpToken: String!) { "
         "loginWithOTPV2(email: $email, otpCode: $otpCode, otpToken: $otpToken) { __typename "
         "... on MobileLoginResponse { userSessionToken } } }")
_ACCOUNT = ("query getUserInfo { currentUser { __typename id vehicles { id name vas { __typename vasVehicleId "
            "vehiclePublicKey } vehicle { __typename id model modelYear vehicleState { __typename supportedFeatures { "
            "__typename name status } } } } enrolledPhones { __typename vas { __typename vasPhoneId publicKey } "
            "enrolled { __typename deviceType deviceName vehicleId identityId } } } }")
_ENROLL = ("mutation EnrollPhone($attrs: EnrollPhoneAttributes!) { enrollPhone(attrs: $attrs) { __typename success } }")
_DISENROLL = ("mutation DisenrollPhone($attrs: DisenrollPhoneAttributes!) { disenrollPhone(attrs: $attrs) { "
              "__typename success } }")
_KEYS = ("query DriversAndKeys($vehicleId: String) { getVehicle(id: $vehicleId) { __typename id invitedUsers { __typename "
         "... on ProvisionedUser { userId devices { mappedIdentityId deviceName isPaired isEnabled } } } } }")
_SIGN_IN_CODES = {"UNAUTHENTICATED", "BAD_CURRENT_PASSWORD", "SESSION_MANAGER_ERROR"}


@dataclass(frozen=True)
class PhoneKey:
    """our phone key, as Rivian lists it for one vehicle"""
    identity_id: str
    phone_id: str


@dataclass(frozen=True)
class Vehicle:
    id: str
    name: str
    model: str = ""
    year: int | None = None
    features: dict = field(default_factory=dict)    # {name: "AVAILABLE", ...}
    public_key: str = field(default="", repr=False)
    vas_id: str = field(default="", repr=False)
    phone: PhoneKey | None = field(default=None, repr=False)

    def can(self, feature):
        return self.features.get(feature) == "AVAILABLE"


class Cloud:
    """async with Cloud(store) as cloud. session: an aiohttp session of your own, which stays yours to close"""

    def __init__(self, store=None, session=None):
        self.store = store or MemoryStore()
        self.keys = self.store.load() or Keys()
        self._session, self._ours = session, session is None
        self._waiting = None                        # (email, otpToken) between the password and the code
        self._user = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        await self.close()

    async def close(self):
        if self._ours and self._session is not None:
            await self._session.close()
            self._session = None

    @property
    def session(self):
        if self._session is None:
            self._session = aiohttp.ClientSession()
        return self._session

    @property
    def signed_in(self):
        return bool(self.keys.user_session)

    def _headers(self):
        k = self.keys
        return {**HEADERS, **{n: x for n, x in (("Csrf-Token", k.csrf), ("A-Sess", k.app_session), ("U-Sess", k.user_session))
                              if x}}

    async def ask(self, operation, query, variables=None):
        """one request to the gateway -> its data"""
        try:
            async with self.session.post(GATEWAY, headers=self._headers(), timeout=aiohttp.ClientTimeout(total=TIMEOUT_S),
                                         json={"operationName": operation, "query": query,
                                               "variables": variables or {}}) as r:
                status, text = r.status, await r.text()
        except (aiohttp.ClientError, TimeoutError) as e:
            raise RivableError(f"couldn't reach Rivian ({type(e).__name__})") from e
        try:
            j = json.loads(text)
        except ValueError:
            j = None
        if not isinstance(j, dict):
            raise RivableError(f"Rivian answered {status}, and not in JSON")
        if j.get("errors"):
            e = j["errors"][0]
            x = e.get("extensions") or {}
            code, why = x.get("code"), x.get("reason")
            say = " ".join(str(w) for w in (e.get("message") or "refused", f"({why or code})" if why or code else "") if w)
            if code in _SIGN_IN_CODES or why == "INVALID_OTP":
                raise SignInError(say)
            raise RefusedError(say, why or code)
        if status >= 400:
            raise RivableError(f"Rivian answered {status}")
        return j.get("data") or {}

    # ---- signing in ---------------------------------------------------------------------------------------------------

    async def sign_in(self, email, password):
        """-> True when signed in, False when Rivian has sent a code: then enter_code()"""
        self.keys.user_session = ""
        t = (await self.ask("CreateCSRFToken", _CSRF)).get("createCsrfToken") or {}
        self.keys.csrf, self.keys.app_session = t.get("csrfToken") or "", t.get("appSessionToken") or ""
        d = (await self.ask("Login", _LOGIN, {"email": email, "password": password})).get("login") or {}
        if d.get("otpToken"):
            self._waiting = (email, d["otpToken"])
            return False
        self._signed_in(d)
        return True

    async def enter_code(self, code):
        if not self._waiting:
            raise SignInError("there's no sign-in waiting for a code")
        email, token = self._waiting
        d = await self.ask("LoginWithOTP", _CODE, {"email": email, "otpCode": str(code).strip(), "otpToken": token})
        self._signed_in(d.get("loginWithOTPV2") or {})
        self._waiting = None

    def _signed_in(self, d):
        if not d.get("userSessionToken"):
            raise SignInError("Rivian answered without a session")
        self.keys.user_session = d["userSessionToken"]
        self.store.save(self.keys)

    # ---- the vehicles, and our key ------------------------------------------------------------------------------------

    async def vehicles(self):
        if not self.signed_in:
            raise SignInError("sign in first")
        u = (await self.ask("getUserInfo", _ACCOUNT)).get("currentUser") or {}
        self._user = u.get("id")
        ours = public_hex(self.keys.private_key).lower() if self.keys.private_key else None
        phone = next((p for p in u.get("enrolledPhones") or []
                      if ours and str((p.get("vas") or {}).get("publicKey") or "").lower() == ours), None)
        out = []
        for v in u.get("vehicles") or []:
            car, vas = v.get("vehicle") or {}, v.get("vas") or {}
            listed = ((car.get("vehicleState") or {}).get("supportedFeatures")) or []
            out.append(Vehicle(
                id=v["id"], name=v.get("name") or car.get("model") or "Rivian", model=car.get("model") or "",
                year=car.get("modelYear"), features={f["name"]: f.get("status") for f in listed if f.get("name")},
                public_key=vas.get("vehiclePublicKey") or "", vas_id=vas.get("vasVehicleId") or "",
                phone=self._phone(phone, v["id"])))
        return out

    @staticmethod
    def _phone(phone, vehicle_id):
        got = (phone or {}).get("enrolled") or []
        mine = next((e for e in (got if isinstance(got, list) else [got]) if e.get("vehicleId") == vehicle_id), None)
        if not mine or not mine.get("identityId"):
            return None
        return PhoneKey(mine["identityId"], (phone.get("vas") or {}).get("vasPhoneId") or "")

    async def vehicle(self, which=None):
        """by id or name; the only one there is when which is left out"""
        got = await self.vehicles()
        if which:
            want = str(which).strip().lower()
            got = [v for v in got if want in (v.id.lower(), v.name.lower())]
        if len(got) != 1:
            raise NotSetUpError("no vehicle like that on the account" if not got else
                                "which vehicle? " + ", ".join(v.name for v in got))
        return got[0]

    async def add_key(self, vehicle, name=DEVICE_NAME):
        """make our phone key if there isn't one, and add it to the account for this vehicle -> the vehicle, with its key.
        The vehicle itself takes no commands from it until it's paired (pairing.py)"""
        if not self.keys.private_key:
            self.keys.private_key, _ = new_phone_key()
            self.store.save(self.keys)              # before Rivian has it: a key it knows and we lost is no use
        now = await self.vehicle(vehicle.id)
        if now.phone:
            return now
        d = await self.ask("EnrollPhone", _ENROLL, {"attrs": {
            "userId": self._user, "vehicleId": vehicle.id, "publicKey": public_hex(self.keys.private_key),
            "type": DEVICE_TYPE, "name": name}})
        if not (d.get("enrollPhone") or {}).get("success"):
            raise RefusedError("Rivian didn't add the phone key")
        now = await self.vehicle(vehicle.id)
        if not now.phone:
            raise NotSetUpError("Rivian added the key but doesn't list it yet; try again in a minute")
        return now

    async def remove_key(self, vehicle):
        """take our phone key off the account for this vehicle"""
        if not vehicle.phone:
            return
        d = await self.ask("DisenrollPhone", _DISENROLL, {"attrs": {"enrollmentId": vehicle.phone.identity_id}})
        if not (d.get("disenrollPhone") or {}).get("success"):
            raise RefusedError("Rivian didn't remove the phone key")

    async def paired(self, vehicle):
        """has the vehicle itself accepted our key? None when Rivian doesn't list it"""
        if not vehicle.phone:
            return None
        d = await self.ask("DriversAndKeys", _KEYS, {"vehicleId": vehicle.id})
        for u in (d.get("getVehicle") or {}).get("invitedUsers") or []:
            for x in u.get("devices") or []:
                if x.get("mappedIdentityId") == vehicle.phone.identity_id:
                    return bool(x.get("isPaired"))
        return None

    # ---- a command ----------------------------------------------------------------------------------------------------

    async def send(self, vehicle, topic, body, command_id=None, now=None):
        """sign one message and hand it to Rivian. Returning means Rivian took it, nothing about the vehicle: Truck.do()
        is what waits for its answer"""
        if not (self.keys.private_key and vehicle.phone and vehicle.public_key):
            raise NotSetUpError(f"{vehicle.name} has no phone key yet: add one, then pair it")
        cid = command_id or uuid.uuid4()
        d = await self.ask("SendRemoteCommand", protocol.SEND, {
            "vehicleId": vehicle.id, "model": topic, "parallaxPayloadB64": protocol.envelope(
                topic, body, vehicle.id, vehicle.phone.identity_id, shared_key(self.keys.private_key, vehicle.public_key),
                time.time() if now is None else now, cid)})
        if not (d.get("sendParallaxPayload") or {}).get("success"):
            raise RefusedError("Rivian didn't take the command")
        return cid
