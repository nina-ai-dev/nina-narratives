# A bridge author's reference: what a provider's capability is in her ontology

A plugin's `bridge.yaml` says, for each verb it offers, which **deed** on which **class** it is (`offers:`), and
which verbs only read (`own: {effects: state}`). The device types and trait lists of the common ecosystems stay
in the plugin; this table is where to look up what such a capability comes to here. It is written from general
knowledge of the Matter application clusters and Google Home's traits, as a starting point: check the spec's
current version for the cluster or trait you bridge, and let `ontology/check.py` and `joint.py` judge the result.

Rules of thumb:

- One verb, one deed. A verb that can be two deeds (a toggle; "set" that also turns on) is two verbs, or carries
  `where:` on a slot, or is `hers: false` for the one a person only ever asks.
- A capability that **settles** (asked twice, done once: on, off, a setpoint) and one that **piles** (up, down,
  next, add) are different deeds even on the same cluster: `set` against `raise`/`lower`.
- What a detector reports is not a deed: it is a reading for the world, or an occurrence that arose.
- A lock, a door and a publication are lasting; do not bridge them as the mild thing next to them.

| capability | Matter cluster | Google Home trait | deed, class | notes |
|---|---|---|---|---|
| on / off | On/Off | OnOff | `begin` / `end` of the function (`lighting`, `airing`, `heating`, …) | the class is the device's function, not "switch" |
| level by steps | Level Control (Step, Move) | Brightness (relative) | `raise` / `lower` | piles |
| level to a value | Level Control (MoveToLevel) | Brightness (absolute) | `set`, `lighting` | settles |
| colour, colour temperature | Color Control | ColorSetting | `set`, `lighting` | |
| a room's target temperature | Thermostat (Occupied…Setpoint) | TemperatureSetting | `set`, `climate` | a goal the world keeps (`wanted`); comfort's AIM |
| heating or cooling mode | Thermostat (SystemMode) | TemperatureSetting (mode) | `begin` / `end` of `heating` / `cooling` | |
| fan on, speed | Fan Control | FanSpeed, OnOff | `begin` / `end` of `airing`; `raise` / `lower` | |
| humidity target | (no common cluster) | HumiditySetting | `set`, `climate` | |
| blinds, shades | Window Covering | OpenClose | `begin` / `end` of `shading`, or `open` / `shut` an `opening` | pick by what the household calls it |
| a window, a garage door | Window Covering, (device specific) | OpenClose | `open` / `shut`, `window` / `door` | opening a door is lasting |
| a lock | Door Lock | LockUnlock | `open` / `shut`, `lock` | unlocking is lasting; locking is mild |
| play, pause, resume, stop | Media Playback | TransportControl, MediaState | `begin` / `pause` / `resume` / `end` of `music` / `viewing` | |
| next, previous | Media Playback | TransportControl | `set`, `music` / `viewing` | a choice, not a level |
| volume | Level Control on a speaker; Audio Output | Volume | `raise` / `lower`; to a value: `set` | |
| a scene | Scenes Management | Scene | `set`, `scene` | put back only to what it was (`restores`) |
| a timer | (none) | Timer | `begin` / `end`, `timer` | hers already: bridge only a device's own timer |
| a robot's run | RVC Run Mode, Operational State | StartStop, Dock | `begin` / `pause` / `resume` / `end`, `cleaning` | |
| a wash, a dry cycle | Laundry Washer Mode, Operational State | StartStop, RunCycle | `begin` / `end`, `washing` | beginning it is checked (supplies) |
| smoke, carbon monoxide | Smoke CO Alarm (events) | SensorState (SmokeLevel, CarbonMonoxideLevel) | not a deed: `arose(smoke, S)`, `arose(gas, S)` | told at once, through quiet |
| a water leak | Boolean State on a leak detector | SensorState (WaterLeak) | not a deed: `arose(leak, S)` | |
| temperature, humidity | Temperature Measurement, Relative Humidity Measurement | TemperatureControl (read), SensorState | not a deed: a reading (`own: {effects: state}`) | |
| presence, occupancy | Occupancy Sensing | OccupancySensing | not a deed: a reading | |
| arming a security system | (none) | ArmDisarm | not her `arm` / `disarm` (those keep a routine): no class yet | propose a class before bridging |
| energy, power | Electrical Power / Energy Measurement | EnergyStorage | not bridged: no class yet | only when a home has a meter |
