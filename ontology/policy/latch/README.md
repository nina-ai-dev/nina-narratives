Which deed on which class is barred in which state of the car is `fields/car-conditions.yaml`, for her rules, her host
and the plugin alike. `conditions.llp` is made from it (`ontology/tools/conditions.py`, `--check`); a row added there
is a row here, and no rule changes. The plugin refuses on the same table, and the vehicle's protection is above both.
A request is decided once: agency's check of who may ask comes first, nothing is kept for a stop or an unlocking.
For a lasting deed, no state of the car told is a state not known. A small one goes on to the plugin then.
`on_asking` is the one line a lasting deed of the table needs here: is asking for it the yes (a door), or not (a lock)?
That a door is locked is read of `stands_at(lock, place, closed)` (`interfaces/car/car_standing`), at every place of
the car: an asking does not say which door, so she refuses only what is locked whichever was meant. With one lock open
or not heard of, the plugin's own refusal (`car_reach`: barred) is what a person hears of a locked door.
