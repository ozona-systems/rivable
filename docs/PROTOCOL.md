# Rivian Parallax — owner command reference

How an owner's own tools talk to their own Rivian over the newer "Parallax" layer: how a
message is signed, how the truck answers, and every command and read the app uses. Observed
from the consumer app and confirmed against a Gen 1 R1T. The older `sendVehicleCommand` path
(locks, closures, lights, charging start/stop) still works and is noted where it differs.

## Signing

A command is a short protobuf operation, signed with the owner's enrolled phone key:

1. ECDH on P-256 between the phone key and the vehicle's public key → shared secret.
2. HKDF-SHA256 over the secret, empty `info`, 32-byte key.
3. HMAC-SHA256 over the operation bytes with that key → the tag the truck checks.

The signed envelope goes as a GraphQL mutation, `sendParallaxPayload`
(`meta: { isVehicleModelOp: true, requiresWakeup: true }`). The mutation returning `success`
means Rivian's cloud took it — it says nothing about the truck.

## The truth is the truck's answer

Subscribe to `vehicleCommandStatePx(commandId)` **before** sending, then read the reply:

| code | meaning |
|---|---|
| 0 | undefined |
| 1 | success |
| 2 | failed |
| 3 | invalid request |
| 4 | not supported |
| 5 | timeout |

Only `complete` + `success` is done. Where the state shows the effect (charge limit, pet mode),
the state is the better witness; where it can't (honk), the answer is all there is.

## Naming convention

Every topic is `domain.subsystem.name`:

- **command** — the name is a verb: `comfort.cabin.set_defrost_defog`, `body.locks.lock`
- **state/telemetry** — the name is a noun: `vehicle.power.state`, `comfort.cabin.pet_mode_status`

Commands live in the app's dispatch table; nothing outside it is ever sent. That is the whole
rule for safe use: send a topic the app sends, never one assembled by hand.

## Commands

| topic | payload | effect | status |
|---|---|---|---|
| `comfort.cabin.set_pet_mode` | `08 01` on / `08 02` off | Pet Comfort | confirmed |
| `comfort.cabin.set_climate_hold` | `08 01` on / `08 02` off | Rivian's own climate hold | confirmed |
| `comfort.cabin.set_defrost_defog` | `08 03` on / `08 04` off | defrost | confirmed |
| `comfort.cabin.enable_preconditioning` / `disable_preconditioning` | — | cabin precondition | via old path |
| `comfort.cabin.set_preconditioning_temperature` | temp | cabin target | via old path |
| `comfort.cabin.set_cabin_surface` | surface | seats / wheel | via old path |
| `charging.energy.set_charge_limit` | field 1 = percent (50–100) | charge limit | confirmed |
| `charging.energy.start_charging` / `stop_charging` | — | charging | via old path |
| `body.locks.lock` / `unlock` | — | locks | via old path |
| `body.closures.open` / `close` | closure id | frunk / tailgate | via old path |
| `body.lights.flash` | — | flash | via old path |
| `vehicle.horn.honk` | empty | horn | **refused** — FORBIDDEN for our key |
| `security.alarm.enable_panic` / `disable_panic` | — | panic | untested |
| `security.video_monitoring.enable` / `disable` / `start_live_streaming` / `start_video_download` | — | Gear Guard video | untested |
| `ota.install.install_now` | — | install a staged update | untested |

### Media (`media.remote_control.*`)
Start with `media.remote_control.subscription` `{1: 1}`, stop with `{1: 2}`. Control on
`media.remote_control.control`: field 2 standard action (PLAY 1, PAUSE 2, STOP 3, NEXT 4,
PREVIOUS 5, SEEK 6, VOL_UP 20, DOWN 21, MUTE 22, UNMUTE 23, SET_LEVEL 25, SELECT_SOURCE 30),
field 10 position ms, 23 volume, 24 source. Reads: `.state`, `.capabilities`, `.availability`,
`.queue`. **Not supported on the Gen 1 R1T** — nothing on the truck subscribes, so every send
comes back "no responders." The code is kept for trucks/firmware that do carry it.

## Reads (subscribe, never sent)

- **charge / energy**: `energy.high_voltage.battery_state`, `energy.low_voltage.battery_state`,
  `charging.session.{status,soc_slider,time_estimation,trip_target,notification,remote_command}`,
  `charging.schedule.time_window`, `charging.smart_charging.*`
- **parked energy**: `energy_edge_compute.graphs.parked_energy_distributions`,
  `charge_session_breakdown`, `v2l_graph`, `v2l_session_breakdown`
- **climate**: `comfort.cabin.{pet_mode,climate_hold,defrost_defog,hvac_settings,seat_conditioning}_status`,
  `cabin_temperatures`, `cabin_ventilation_setting`, `comfort.user_modes.state`
- **body**: `body.{locks,closures,windows}.states`, `body.trailer.state`
- **security**: `security.access.*`, `security.alarm.state`, `security.video_monitoring.state`
- **vehicle / OTA**: `vehicle.{power,network}.state`, `vehicle.profiles.active_user`,
  `vehicle.wheels.vehicle_wheels`, `ota.{deployment,ota_state,user_schedule}.*`

## Where a missing capability would sit — and the outlet gap

By the convention, a remote 120 V outlet switch would be a verb under energy or body, e.g.
`charging.energy.set_outlet` or a `body.*.set_*`. No such command exists in the dispatch, and
there is no GraphQL mutation for it either. The outlets ("Field Outlet", V2L) appear only as
reads — `outletState`, `isFieldOutletSessionActive`, `outletsEnergyConsumedKwh`, the
`energy_edge_compute.graphs.v2l_*` graphs. **The app can show the outlets but cannot switch,
time, or schedule them.** The on-screen Timer is a vehicle-local control with no cloud command
behind it. Same for Camp mode: no command. This is settled by enumerating the full command
surface against the full topic surface, not by trial.

## Safe-test protocol

1. Confirm the topic is in the app's dispatch (above). Never send a hand-built topic.
2. Read the current state first.
3. Send once, in a safe state, subscribing to the command-state reply before the send.
4. Judge by the truck's own answer, not the cloud's `success`.
5. Revert to the prior value; report acknowledged / unconfirmed / refused exactly.

Confirmed this way on a Gen 1 R1T (2026.46.0): charge limit, defrost on/off, climate hold
on/off — each set, confirmed, and put back. Honk is refused for an enrolled key (the old
`HONK_AND_FLASH_LIGHTS` too). Media is not supported.
