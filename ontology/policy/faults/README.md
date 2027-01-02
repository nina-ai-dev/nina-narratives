# The car's reports

The systems a fault is reported in are classes of hers (`classes/car.llp`: `car_system < class`, from her
vocabulary's `domains/vehicle`), and no rule names one: a rule speaks of a system and of the group it stands under. A source's part is one of these classes, or a
`vehicle_system` where it has none; a maker's pack therefore brings new parts and codes and no new rule. Her host
tells the atoms below by class, as the contract `interfaces/car/car_faults` says for her host and for the plugin.
Her host's half is still owed: `ontology/GENERALITY.md`.

On a diagnostic beat the host checks each system once with fault_check, even on a quiet drive.
Give fault_came after sustained presence, also fault_back on a return this drive.
Only sustained absence from a heard source gives fault_cleared. Silence leaves the report open.
Give fault_start once per new drive, separately from sensor changes and a person's words.
The open drive is each system's own. The current advice includes every other open system of its group.
A group that compounds (`compounds(G, stop)`) has a single advice, and counts only when one of its open members asks for care by itself: a lazy sensor and a slow thermostat are two notes, and no stop. Give one fault_bundle for its fault_member list.
The voice reads fault_says, fault_bundle and fault_gone through moment. Never read a code unasked.
The screen and the history belong to the plugin and need no voice permission.
