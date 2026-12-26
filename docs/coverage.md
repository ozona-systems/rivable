# What rivable covers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/coverage-dark.svg">
  <img src="img/coverage-light.svg" width="100%" alt="How many commands and readings are confirmed on a vehicle, by group">
</picture>

**Confirmed** means done on a real vehicle, on that vehicle's own word: a Gen 1 R1T, software 2026.46.0, 25 December 2026.
A confirmed reading is one that R1T sends, and that reads right against the vehicle.
**Untested** means the message is the one rivian-python-client sends, byte for byte, and we haven't tried it on a vehicle. For a reading,
our vehicle doesn't send it.
**Refused** means we tried, and it can't be done with an added phone key.

A vehicle takes a command only if Rivian lists it as able to. `rivable` checks that list first, and `truck.can("lock")` asks
it.

What's left untested is the tailgate and the gear tunnel, which can't be shut from outside, the charge port, and the R1S's
liftgate. The rear seats' heat is confirmed on the vehicle's answer alone: we found nothing in its state to check it against.

<!-- from the catalog: python -m rivable.coverage docs/coverage.md -->
## Commands

| Command | Does | Value | Status |
|---|---|---|---|
| `pet_comfort_on` | Pet Comfort on | – | confirmed |
| `pet_comfort_off` | Pet Comfort off | – | confirmed |
| `climate_hold_on` | Climate hold on | – | confirmed |
| `climate_hold_off` | Climate hold off | – | confirmed |
| `defrost_on` | Defrost on | – | confirmed |
| `defrost_off` | Defrost off | – | confirmed |
| `climate_on` | Warm or cool the cabin | – | confirmed |
| `climate_off` | Stop that | – | confirmed |
| `cabin_temperature` | The cabin temperature | °C, 16 to 29 | confirmed |
| `driver_seat_heat` | Driver seat heat | 0 (off) to 3 | confirmed |
| `passenger_seat_heat` | Passenger seat heat | 0 (off) to 3 | confirmed |
| `rear_left_seat_heat` | Rear left seat heat | 0 (off) to 3 | confirmed |
| `rear_right_seat_heat` | Rear right seat heat | 0 (off) to 3 | confirmed |
| `driver_seat_vent` | Driver seat cooling | 0 (off) to 3 | confirmed |
| `passenger_seat_vent` | Passenger seat cooling | 0 (off) to 3 | confirmed |
| `wheel_heat` | Steering wheel heat | 0 (off) to 3 | confirmed |
| `charge_limit` | The charge limit | %, 50 to 100 | confirmed |
| `start_charging` | Start charging | – | confirmed |
| `stop_charging` | Stop charging | – | confirmed |
| `lock` | Lock everything | – | confirmed |
| `unlock` | Unlock everything | – | confirmed |
| `open_frunk` | Open the frunk | – | confirmed |
| `close_frunk` | Close the frunk | – | confirmed |
| `open_tailgate` | Drop the tailgate (R1T) | – | untested |
| `open_liftgate` | Open the liftgate (R1S) | – | untested |
| `close_liftgate` | Close the liftgate (R1S) | – | untested |
| `open_left_gear_tunnel` | Release the left gear tunnel door (R1T) | – | untested |
| `open_right_gear_tunnel` | Release the right gear tunnel door (R1T) | – | untested |
| `open_charge_port` | Open the charge port door | – | untested |
| `close_charge_port` | Close the charge port door | – | untested |
| `open_windows` | Open the windows | – | confirmed |
| `close_windows` | Close the windows | – | confirmed |
| `gear_guard_video_on` | Gear Guard video on | – | confirmed |
| `gear_guard_video_off` | Gear Guard video off | – | confirmed |

## Readings

| Reading | Says | Status | Rivian's topic |
|---|---|---|---|
| `battery` | charge in %, the pack's capacity, cell temperature | confirmed | `energy.high_voltage.battery_state` |
| `charging` | what's plugged in, and whether it charges | confirmed | `charging.session.status` |
| `charge_limit` | the charge limit | confirmed | `charging.session.soc_slider` |
| `charge_time` | minutes left to the limit | confirmed | `charging.session.time_estimation` |
| `charge_session` | this charge: kW, kWh, and where it went | confirmed | `energy_edge_compute.graphs.charge_session_breakdown` |
| `parked_energy` | where the charge went while parked | confirmed | `energy_edge_compute.graphs.parked_energy_distributions` |
| `field_outlet` | field charging: kW going out, kWh used | untested | `energy_edge_compute.graphs.v2l_session_breakdown` |
| `field_outlet_graph` | field charging, bar by bar | untested | `energy_edge_compute.graphs.v2l_graph` |
| `pet_comfort` | Pet Comfort, and whether the cabin is holding | confirmed | `comfort.cabin.pet_mode_status` |
| `climate_hold` | climate hold, and when it ends | confirmed | `comfort.cabin.climate_hold_status` |
| `defrost` | defrost | confirmed | `comfort.cabin.defrost_defog_status` |
| `climate` | warming or cooling the cabin | confirmed | `comfort.cabin.cabin_preconditioning_status` |
| `temperatures` | inside, outside and what it's set to, °C | confirmed | `comfort.cabin.cabin_temperatures` |
| `locks` | each lock | confirmed | `body.locks.states` |
| `closures` | each door, window, bin and gate | confirmed | `body.closures.states` |
| `power` | asleep, standby, ready or driving | confirmed | `vehicle.power.state` |

## In the Rivian app, not in rivable

| What | Status | Why |
|---|---|---|
| Honk | refused | Rivian answers FORBIDDEN to an enrolled key, this way and the older one |
| Media | untested | a Gen 1 R1T has nothing listening for it, so there was nothing to test against. The messages are in [parallax.md](parallax.md#media) |
| Flash the lights | untested | works the older way (sendVehicleCommand) in rivian-python-client |
| Panic alarm | untested | it sets off a siren |
| Live camera, video download | untested | needs a video connection; rivian-python-client has it |
| Install an update | untested | it takes the vehicle out of use, and can't be undone |
<!-- end -->

## Asked for often, and not possible

- **Turning the 120 V outlets on, or setting their timer.** The Rivian app has no command for either. See
  [field charging](field-charging.md).
- **Camp Mode.** The app has no command for it. The vehicle does report it.

If you try an untested one, please open a "Vehicle report" issue: the model, the software version, and what it answered.
