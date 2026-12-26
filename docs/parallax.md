# How the API works

Rivian doesn't document this. It's worked out from what the Android app, version 3.19.0, sends and expects, from
[rivian-python-client](https://github.com/bretterer/rivian-python-client), and from one Gen 1 R1T. Names in `code` are
Rivian's own. Field names are ours: only their numbers matter.

## The short version

There are two connections. Everything you ask goes to a **gateway** over HTTPS, as GraphQL. Everything the vehicle says comes
back on a **live line**, a websocket.

**Parallax** is what travels over them. Each message has a **topic**, such as `charging.energy.set_charge_limit`, and a small
protobuf body. A topic is either a reading the vehicle sends or a command it takes. The older way, `sendVehicleCommand`,
still works beside it.

A command goes like this:

1. Open the live line and ask for the answer to a command id you've made up.
2. Sign the command with your phone key and hand it to the gateway. It says `success`: it has taken the message.
3. Rivian wakes the vehicle if it's asleep.
4. The vehicle's answer comes on the live line: waking up, checking, doing it, complete.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/answer-dark.svg">
  <img src="img/answer-light.svg" width="100%" alt="A command goes to Rivian's cloud, on to the vehicle, and is done when the vehicle says it's complete">
</picture>

Only **complete with success** means it was done. Ask before you send, or a quick answer is lost.

## The gateway

`POST https://rivian.com/api/gql/gateway/graphql`

| Header | From |
|---|---|
| `Csrf-Token`, `A-Sess` | `createCsrfToken` |
| `U-Sess` | signing in |
| `Apollographql-Client-Name` | `com.rivian.android.consumer` |

Signing in is `createCsrfToken`, then `login`. With two-factor on, `login` gives an `otpToken` instead of a session, and
`loginWithOTPV2` takes that and the code. Errors come as GraphQL `errors`, with `extensions.code` and sometimes a `reason`.

## The phone key

A command is signed with a key the vehicle knows. It's the same kind of key as a phone's.

1. Make a P-256 key pair. The private half never leaves you.
2. `enrollPhone` adds the public half to the account for one vehicle. An account holds a limited number.
3. Pair it over Bluetooth, sitting in the vehicle. Until then the vehicle ignores it.

`getUserInfo` then lists what signing needs: the vehicle's `vehiclePublicKey`, and the key's `identityId` for that vehicle.
Each vehicle has a different one.

## Signing a command

The signing key is ECDH between your private key and the vehicle's public one, then HKDF-SHA256 with no salt and empty info,
32 bytes long.

The **operation** is what's signed:

| Field | | |
|---|---|---|
| 1 | string | the topic |
| 2 | enum | 3, a request |
| 3 | bytes | the command id, 16 bytes of a UUID |
| 4 | bytes | the command's own body, left out when empty |
| 5 | message | when: 1 seconds, 2 nanoseconds |
| 7 | string | the vehicle id |

It goes in an **envelope**:

| Field | | |
|---|---|---|
| 10 › 2 | bytes | the operation, exactly as signed |
| 12 | message | when, the same again |
| 16 | bytes | the command id again |
| 17 › 1 › 1 | enum | 1, HMAC-SHA256 |
| 17 › 1 › 2 | bytes | the signature, 32 bytes |
| 17 › 2 | string | the `identityId` |

In base64, that's `parallaxPayloadB64`:

```graphql
mutation SendRemoteCommand($vehicleId: String!, $model: String!, $parallaxPayloadB64: String!) {
  sendParallaxPayload(payload: $parallaxPayloadB64, meta: { vehicleId: $vehicleId model: $model
    isVehicleModelOp: true requiresWakeup: true }) { success sequenceNumber }
}
```

`model` is the topic. A signed message can be sent again until the vehicle finds it too old, so treat it as a secret.

## The live line

`wss://api.rivian.com/gql-consumer-subscriptions/graphql`, subprotocol `graphql-transport-ws`. Send `connection_init` with the
session, wait for `connection_ack`, then subscribe. It drops every few minutes as a matter of course: reconnect and subscribe
again.

**Rivian limits how often you connect.** About 20 new lines in four minutes was too many (25 December 2026): each one after
that was closed with code 1013, "Rate limited". It was open again when we next tried, 13 minutes later. rivable raises a
`RefusedError` with the code `RATE_LIMITED`, and that command was never sent. `truck.do()` opens a line for each command, so
leave time between them, and don't count on a later command to undo an earlier one.

| Subscription | Gives |
|---|---|
| `parallaxMessages(vehicleId, rvms)` | the topics in `rvms`: the last message on each, then each new one |
| `vehicleCommandStatePx(vehicleId, commandId)` | the vehicle's answer to one command |

Listening doesn't wake a vehicle.

## The answer

| Field | | |
|---|---|---|
| 3 | enum | how far: 1 waking up, 2 checking, 3 doing it, 4 complete |
| 4 | message | it failed on the way: 1 code, 2 words |
| 5 › 1 | enum | the result: 0 undefined, 1 success, 2 failed, 3 invalid request, 4 not supported, 5 timeout |
| 5 › 2 | message | the error: 1 code, 2 words |

What to make of it:

| Answer | `Outcome.done` |
|---|---|
| complete, success, no error | `True` |
| failed, invalid request, not supported, or any error | `False` |
| timeout, undefined, or no answer at all | `None`: it may still do it |

An error saying `no responders` means nothing on that vehicle listens for the topic.

## What a vehicle can do

`supportedFeatures`, in `getUserInfo`, is Rivian's own list for each vehicle. A software update can change it. The app looks
here before showing a control, and so does rivable.

| Feature | Covers |
|---|---|
| `PVS_BD_CMD` | locks, doors, windows, gates |
| `PVS_COMF_CMD` | climate, seats, defrost |
| `PVS_ENRG_CMD` | charging and the limit |
| `PVS_SEC_CMD` | Gear Guard video, the panic alarm |
| `PVS_OTA_CMD` | installing updates |
| `PET_COMFORT_CONTROL`, `CLM_HOLD`, `MEDIA_CONTROL` | the one thing each is named for |

## Command bodies

| Topic | Body |
|---|---|
| `comfort.cabin.set_pet_mode`, `comfort.cabin.set_climate_hold` | 1: 1 on, 2 off |
| `comfort.cabin.set_defrost_defog` | 1: 3 on, 4 off |
| `comfort.cabin.enable_preconditioning`, `.disable_preconditioning` | empty |
| `comfort.cabin.set_preconditioning_temperature` | 1: °C, a float |
| `comfort.cabin.set_cabin_surface` | 1 which, 2 level 0 to 3, 3: 1 off or 2 on, 4: 1 heat or 2 vent |
| `charging.energy.set_charge_limit` | 1: percent |
| `charging.energy.start_charging`, `.stop_charging` | empty |
| `body.locks.lock` | empty |
| `body.locks.unlock` | 1: 1, everything |
| `body.closures.open`, `.close` | 1: which, a packed list |
| `security.video_monitoring.enable_video_monitoring`, `.disable_video_monitoring` | empty |

Surfaces: 1 steering wheel, 5 driver, 7 passenger, 8 rear left, 10 rear right. Closures: 5 frunk, 6 tailgate, 7 liftgate,
8 and 9 left and right gear tunnel, 10 charge port, 10000 all the windows.

## Reading bodies

The common ones. A field that is zero is left out, so an empty message can be a real "off".

| Topic | Fields |
|---|---|
| `energy.high_voltage.battery_state` | 1 › 1 percent, 1 › 2 the pack's capacity in kWh, 2 › 1 cell °C |
| `charging.session.status` | 1 plug: 1 out, 2 in, 3 error, 4 field outlet. 2 state: 1 ready, 3 charging, 4 complete, 8 stopped |
| `charging.session.soc_slider` | 1 the limit, percent |
| `energy_edge_compute.graphs.charge_session_breakdown` | 1 kWh in all, 2 battery, 3 climate, 4 outlets, 5 system, 6 minutes, 7 minutes left, 8 km added, 9 kW |
| `energy_edge_compute.graphs.parked_energy_distributions` | 1 the last 24 h, 2 the last 8 h, 3 this park. In each: 1 kWh in all, 2 climate, 3 outlets, 4 system, 5 Gear Guard, 11 minutes, 12 field outlet |
| `energy_edge_compute.graphs.v2l_session_breakdown` | [field charging](field-charging.md) |
| `comfort.cabin.cabin_temperatures` | 3 inside, 2 outside when it's sent, 4 what it's set to, °C |
| `comfort.cabin.pet_mode_status` | 1: 0 off, 1 on, 2 disabled, 3 fault. 3 cabin: 0 comfortable, 1 cold, 2 hot |
| `comfort.cabin.climate_hold_status` | 1: 1 unavailable, 2 off, 3 on, 4 fault. 4 › 1 when it ends |
| `comfort.cabin.defrost_defog_status` | 1: 1 to 3 on, 4 off |
| `body.locks.states`, `body.closures.states` | 1, repeated: 1 which, 2 state |
| `vehicle.power.state` | 1: 1 asleep, 2 standby, 3 ready, 4 driving |

The app knows about 60 readings. rivian-python-client reads many that rivable doesn't: navigation, tires, updates, departure
schedules.

## Media

A vehicle listed with `MEDIA_CONTROL` can have its audio worked from outside. Ours isn't, so this is unproven, and rivable
doesn't include it.

| Topic | Fields |
|---|---|
| `media.remote_control.subscription` | send 1: 1 to start hearing, 2 to stop |
| `media.remote_control.state` | 1 source, 2 playing, 3 the track (1 title, 2 artist, 3 ms), 5 position ms, 10 muted, 12 volume, 13 and 14 its range |
| `media.remote_control.capabilities` | what the source takes right now |
| `media.remote_control.control` | 2 action: 1 play, 2 pause, 3 stop, 4 next, 5 previous, 6 seek, 22 mute, 23 unmute, 25 volume, 30 source. 10 position ms, 23 volume, 24 source |
