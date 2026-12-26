# Home Assistant

Most owners want [home-assistant-rivian](https://github.com/bretterer/home-assistant-rivian): it has far more entities. This one
is small, and has one idea: a control changes when the vehicle says it did. The two can run side by side, each with a key of
its own.

## Install

1. In HACS, open **Custom repositories** and add `https://github.com/ozona-systems/rivable`, as an **Integration**.
2. Install **Rivable** and restart Home Assistant (2025.1 or newer).
3. **Settings › Devices & services › Add integration › Rivable**, and sign in.

For readings only, turn off **Add a phone key**. It adds no key and shows no controls.

## Pair it

Commands work once the vehicle knows the key. Home Assistant's Bluetooth has to reach the vehicle for this, through its own
adapter or an ESPHome proxy.

1. Sit in the vehicle. On its screen: **Settings › Drivers and Keys**, find **rivable**, press **Set Up**.
2. On the integration, press **Configure**, then **Submit**.

## What you get

| Kind | Entities |
|---|---|
| Sensors | battery, battery capacity, plug, charging, charging power, energy added, time to limit, field charging power and energy, energy and outlets while parked, inside and outside temperature, power state |
| Switches | Pet Comfort, climate hold, defrost |
| Number | charge limit |

An entity is **unavailable** until the vehicle has said something about it, never a made-up zero. When a command isn't done,
Home Assistant shows the vehicle's reason, and an automation sees it as an error.

Locks, doors and windows aren't here, so that no automation opens your vehicle by accident.

## An automation

```yaml
alias: Drop the limit when it stays home
triggers:
  - trigger: time
    at: "20:00:00"
actions:
  - action: number.set_value
    target:
      entity_id: number.r1t_charge_limit
    data:
      value: 70
```
