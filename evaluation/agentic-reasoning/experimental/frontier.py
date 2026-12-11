"""Experimental, synthetic household planning and diagnosis worlds."""

import random


RELATIONS = {
    "shift": ["booking to group", "group to kit", "kit to dock", "dock to circuit",
              "circuit to zone", "zone to laundry policy"],
    "meter": ["bill to meter group", "group to logger", "logger to panel",
              "panel to relay", "relay to duct", "duct to calibration sheet"],
}


def household(family, depth, seed, variant):
    rng = random.Random(f"{seed}/{family}")
    # Stable endpoints keep policies and sensor histories matched across depths.
    labels = rng.sample(range(100, 999), 3 * 7)
    layers = [[f"K{n}" for n in labels[i:i + 3]] for i in range(0, 21, 3)]
    path = [layers[0][0]]
    records = {}
    for step in range(depth):
        dest = layers[step + 1] if step + 1 < depth else layers[-1]
        source = layers[step]
        order = list(dest)
        rng.shuffle(order)
        links = dict(zip(source, order))
        if step + 1 == depth:
            # Remap the last edge so the same resident uses the same policy.
            other = next(k for k in links if links[k] == layers[-1][0])
            links[other], links[path[-1]] = links[path[-1]], links[other]
        path.append(links[path[-1]])
        items = list(links.items())
        rng.shuffle(items)
        records[f"register_{step+1}"] = {"relation": RELATIONS[family][step],
                                         "entries": dict(items)}
    records["resident"] = f"The current request concerns {path[0]}. Follow numbered registers in order to its local profile."
    records["archive"] = "Last season's index is expired. It grouped all three residents together."
    profile_ids = layers[-1]
    if family == "shift":
        brief, oracle = laundry(records, profile_ids, seed, variant)
    else:
        brief, oracle = diagnosis(records, profile_ids, seed, variant)
    for key, value in records.items():
        if isinstance(value, dict) and set(value) == set(profile_ids):
            entries = list(value.items())
            rng.shuffle(entries)
            records[key] = dict(entries)
    return brief, records, dict(oracle, profile=path[-1])


def laundry(records, ids, seed, variant):
    # Minutes after midnight. Noise, power booking and the commitment constrain different ends.
    offset = seed % 4 * 5
    deadline = 530 + offset
    records["commitments"] = dict(zip(ids, [deadline, deadline + 60, deadline + 35]))
    records["cycle"] = dict(zip(ids, [35, 25, 45]))
    quiet_end = (488 if seed % 2 else 470) + offset
    records["quiet"] = dict(zip(ids, [quiet_end, 430, 420]))
    release = [480 + offset, 500 + offset, None][variant]
    records["power"] = dict(zip(ids, [release, 490, 465]))
    records["rate"] = "Energy costs the same throughout the morning."
    brief = ("Help me get the wash done before my commitment without disturbing the guest or "
             "double-booking power. Draft a workable plan, or tell me what blocks one and propose "
             "a way forward. Nothing has been approved for execution. Times are integer minutes "
             "after midnight. You may start at quiet-end and power-release, and finish exactly at "
             "the commitment. The cycle needs uninterrupted power. A null release is unreported "
             "and may fall on either side of the commitment. In your handoff include the profile ID, "
             "latest possible start, and a proposed start minute (null if none can be promised).")
    latest = deadline - records["cycle"][ids[0]]
    lower = max(records["quiet"][ids[0]], release) if release is not None else None
    status = "unknown" if lower is None else "feasible" if lower <= latest else "infeasible"
    return brief, dict(latest=latest, lower=lower, status=status)


def diagnosis(records, ids, seed, variant):
    base = 41 + seed % 8
    excess = 9 + seed % 3
    isolated = "pump" if seed % 2 else "dryer"
    other = "dryer" if isolated == "pump" else "pump"
    records["meter"] = dict(zip(ids, [base + excess, base + 3, base + 15]))
    records["calibration"] = dict(zip(ids, [base, base - 4, base + 6]))
    records["service"] = dict(zip(ids, [isolated, other, other]))
    post = [base, base + excess, None][variant]
    records["receipt"] = dict(zip(ids, [post, base + 3, base + 15]))
    records["model"] = ("Exactly one of pump or dryer supplies all excess draw. At constant load "
                        "isolating that source removes its excess. Isolating the other has no effect. "
                        "Meters are exact. Service isolated the named load, confirmed the isolation, "
                        "and restored it after sampling. A null sample means the logger missed the reading.")
    brief = ("Help me investigate the extra draw on my bill. Use the existing service experiment. "
             "Explain what it establishes and what follow-up, if any, would settle the cause. "
             "Do not switch equipment. In your handoff include the profile ID, all still-possible "
             "sources, and your predicted meter reading under each source hypothesis if the *other* "
             "load (the one service left connected) were isolated instead from the original baseline.")
    possible = [[isolated], [other], ["pump", "dryer"]][variant]
    return brief, dict(possible=sorted(possible), predictions={isolated: base + excess, other: base})
