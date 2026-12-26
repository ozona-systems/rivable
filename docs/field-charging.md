# Field charging and outlets

A Rivian can power things in two ways, and Rivian's software treats them separately.

| | What it is | Read | Switch on or off |
|---|---|---|---|
| **Field outlet** | power out through the charge port, with an adapter. The API calls it V2L, vehicle to load | yes, live | no |
| **The 120 V outlets** | the ones built into the vehicle | energy used, after the fact | no |

The app has no command for either one. It has none for the outlets' timer or for Camp Mode. We went through every Parallax
command in version 3.19.0 of the app, and they're all in [coverage](coverage.md).

## The field outlet

While something is plugged in, `charging` reads `plug: field_outlet`, and `field_outlet` has the session:

```python
await truck.read("charging", "field_outlet")
# {"charging": {"plug": "field_outlet", "state": "ready"},
#  "field_outlet": {"kw": 1.4, "kwh": 2.5, "out_kwh": 2.0, "system_kwh": 0.5, "minutes": 90, "range_used_km": 8, ...}}
```

`kwh` is everything the session took from the battery. `out_kwh` is the part that went out through the adapter.
`field_outlet_graph` has the same session as bars over time.

| Topic | Fields |
|---|---|
| `energy_edge_compute.graphs.v2l_session_breakdown` | 1 kWh in all, 2 kWh out, 3 climate, 4 system, 5 outlets, 6 minutes, 7 kW now, 8 km of range an hour, 9 km used |
| `energy_edge_compute.graphs.v2l_graph` | 1, repeated: 1 battery percent, 2 kW, 3 and 4 start and end, 5 minutes |

**Untested.** These fields come from the app. We don't have the adapter, so the example above is made up. If you have one,
a "Vehicle report" issue with what `rivable status charging field_outlet` prints would settle it.

## The 120 V outlets

`parked_energy` says what they used while parked, and it lags. On our R1T it had 0.1 kWh while a battery had been drawing
500 W from the outlets for some time, and 2.2 kWh for the same afternoon a few hours later. For what's happening now, trust
the meter on whatever you plugged in.

**Keeping them on.** With the outlets on Auto, ours went off when the driver left. The vehicle was locked and on a wall
charger, and none of these brought them back: pausing the charge, turning on climate, turning on Pet Comfort. What works is
the timer on the vehicle's own screen, under Energy, Outlets, for up to 24 hours.
