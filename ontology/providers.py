#!/usr/bin/env python3
"""providers.py: is each plugin tied to the ontology? (methodology/ONTOLOGY-FIRST.md, step 1)

  ontology/providers.py PLUGIN_DIR...            # a report; exit 0
  ontology/providers.py --strict PLUGIN_DIR...   # exit 1 when anything is untied or wrong

A plugin's adapter is ontology.yaml beside its plugin.yaml:

  ontology: nina_ontology
  classes: {scenting: function}                       # its own kinds of device her ontology has no word for, each under one of hers
  entities: {device: {class: device}}                 # its own notions, each of a class
  tools:                                              # every tool of its module that is not Nina's own (nina_*)
    tuya_devices: read                                # changes nothing
    lamp_dim: {deed: set, class: lighting}            # a deed on a class: judged as her proposal
    tuya_control: {class: function, by: action,       # several deeds, told apart by one argument's value
                   deeds: {"on": begin, "off": end, brightness: set}}
    android: {class: play, by: intent,                # a value's deed on a class of its own
              deeds: {book_pause: pause, clock_timer: {deed: begin, class: timer}}}
    tuya_sensors: read
    docs_read: {read: document}                       # changes nothing, and reads a class: her tasks can read it
    kitchen_readings: host                            # her host calls it, never a task: its package's readings or told
  readings:                                           # what it tells her world
    temperature: {quality: temperature, sphere: here}
    speed: {of: airing}                               # a sign of an occurrence (a class), not a place's quality
    battery: own                                      # the plugin's own state: no quality of a place
  provides: {home: [lighting]}                        # her skill, and the classes it is provided for
  watch:                                              # a thing she may hold and read again (nina-live held/)
    journey: {read: travel_journeys, time: at, yes_when: held.disrupted, variable: disrupted,
              edge: "ahead(disruption, outside)", going: leg, ...}
  stock:                                              # a supply's stock its read tool tells (nina-live core/stock.go)
    food: {read: kitchen_stock, short: short}         # the answer's list of what runs low
  coming:                                             # what is planned, so coming today (nina-live core/stock.go)
    cooking: {read: kitchen_week, list: meals, day: date, title: title, args: {from: $today, days: 1}}  # title, args: optional

Checked against ontology/: a class, a deed and a quality exist; the deed applies to the class or one above it; every
tool of plugin.yaml's module is named (host: only a tool its package's bridge names, readings: or told:); a skill it provides is one of hers (provides.yaml) and its classes are that
skill's; a reading of a quality has a way into her world (provides.yaml's carriers). What a plugin leaves untied is
listed, never guessed. A thing it lets her hold (watch:) is one of its entities' classes or a class, read by one of
its read tools, with its time, its yes and its variable; its edge is one of the ontology's edges, pred(class, sphere),
and what goes while it goes is a class. A supply whose stock it reads (stock:) is a stocks: row's supply or a class
below one (provides.yaml), read by one of its read tools, the answer's list of what runs low named (short: a field).
A class it says is coming (coming:) is a plans: row's class or below one, read by one of its read tools, the
answer's list of what is planned and each one's day named (list:, day: fields), and each one's name if it says
(title:, a field, for her words only); its args, if any, are plain values or her host's own ($today: her local day).
After the plugins: the qualities nothing given here reads."""
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def _type(path, name):
    m = re.search(r"type\s+%s\s*\{([^}]*)\}" % name, open(path).read())
    return set(m.group(1).split()) if m else set()


def ontology(root=HERE):
    """Its classes, each class's ancestors, deeds, what a deed applies to, qualities and spheres."""
    cf = os.path.join(root, "classes", "facts.llp")
    af = os.path.join(root, "activity", "facts.llp")
    qf = os.path.join(root, "qualities", "facts.llp")
    up = {}
    for a, b in re.findall(r"\bis_a\(\s*(\w+)\s*,\s*(\w+)\s*\)", open(cf).read()):
        up.setdefault(a, set()).add(b)

    def above(c, seen=None):
        seen = seen if seen is not None else set()
        for p in up.get(c, ()):
            if p not in seen:
                seen.add(p)
                above(p, seen)
        return seen

    classes = _type(cf, "class")
    table = yaml.safe_load(open(os.path.join(root, "provides.yaml"))) or {}
    return {
        "skills": table.get("skills") or {},
        "carriers": {(c["quality"], c["sphere"]) for c in table.get("carriers") or []},
        "supplies": {s["supply"] for s in table.get("stocks") or []},
        "planned": {p["class"] for p in table.get("plans") or []},
        "classes": classes,
        "above": {c: above(c) for c in classes},
        "deeds": _type(af, "deed"),
        "applies": set(re.findall(r"\bapplies\(\s*(\w+)\s*,\s*(\w+)\s*\)", open(af).read())),
        "qualities": _type(qf, "quality"),
        "spheres": _type(qf, "sphere"),
        "edges": _edges(root),
    }


def _edges(root):
    """The ontology's edges: pred P(class, sphere) of its .llp files."""
    out = set()
    for d, _, fs in os.walk(root):
        for f in fs:
            if f.endswith(".llp"):
                out |= set(re.findall(r"^pred\s+(\w+)\(\s*class\s*,\s*sphere\s*\)", open(os.path.join(d, f)).read(), re.M))
    return out


def is_read(v):
    """A read tool's entry: read, or {read: CLASS} (it reads that class: what her tasks can read is told her voice)."""
    return v == "read" or (isinstance(v, dict) and set(v) == {"read"})


def applies(o, deed, cls):
    return any((deed, c) in o["applies"] for c in {cls} | o["above"].get(cls, set()))


def host_tools(plugin_dir, mod):
    """The tools its package's bridge names for her host (module.package's dir: bridge.yaml's readings: and told:)."""
    pkg = mod.get("package") or {}
    path = os.path.join(plugin_dir, str(pkg.get("dir") or ""), "bridge.yaml")
    if not pkg.get("dir") or not os.path.exists(path):
        return set()
    b = yaml.safe_load(open(path)) or {}
    return {(b.get(k) or {}).get("tool") for k in ("readings", "told")} - {None}


def with_own_classes(o, classes):
    """A plugin's own classes (classes: {NAME: PARENT}): the kinds of its own devices her ontology has no word for (the
    user, 2026-12-12: "literally Home Assistant devices", the plugin's domain, not her ontology), each under one of
    hers, so a deed on it is one on its parent wherever her rules are asked (nina-live app/adapter.go). A name of hers
    is not taken again (no second name for one thing). -> (o with them, problems)."""
    if not classes:
        return o, []
    if not isinstance(classes, dict):
        return o, [("classes", "{NAME: PARENT}: %r" % (classes,))]
    out, mine = [], {}
    for c, parent in classes.items():
        if c in o["classes"]:
            out.append((c, "is a class of hers already: name its deeds on it, not a class of its own"))
        elif not re.fullmatch(r"[a-z][a-z0-9_]*", str(c)):
            out.append((c, "a name of lower-case letters, digits and _"))
        elif parent not in o["classes"]:
            out.append((c, "its parent %s is not in the ontology" % (parent,)))
        else:
            mine[c] = parent
    if not mine:
        return o, out
    above = dict(o["above"])
    for c, parent in mine.items():
        above[c] = {parent} | o["above"].get(parent, set())
    return dict(o, classes=o["classes"] | set(mine), above=above), out


def check(plugin_dir, o):
    """-> (name, kind, problems): problems are (what, why) pairs; none: tied."""
    man = yaml.safe_load(open(os.path.join(plugin_dir, "plugin.yaml"))) or {}
    name, kind = man.get("name", "?"), man.get("kind", "?")
    mod = man.get("module") or {}
    tools = [t["name"] for t in (mod.get("tools") or []) if not t["name"].startswith("nina_")]
    tools += [t for t in (man.get("tools") or []) if isinstance(t, str)]  # a builtin's own tools (the app's), by name
    reads = bool(mod.get("home") or mod.get("readings"))
    skills = sorted((man.get("provides") or {}).keys())
    if mod.get("channel"):
        skills.append("channel")
    path = os.path.join(plugin_dir, "ontology.yaml")
    out = []
    if not os.path.exists(path):
        if tools or reads or skills:
            out.append(("ontology.yaml", "none: %d tools, readings %s, provides %s"
                        % (len(tools), "yes" if reads else "no", skills or "nothing")))
        return name, kind, out
    ad = yaml.safe_load(open(path)) or {}
    o, why = with_own_classes(o, ad.get("classes"))
    out += [("class " + str(c), w) for c, w in why]
    for e, v in (ad.get("entities") or {}).items():
        c = (v or {}).get("class")
        if c and c not in o["classes"]:
            out.append(("entity " + e, "class %s is not in the ontology" % c))
    named = ad.get("tools") or {}
    for t in tools:
        v = named.get(t)
        if v is None:
            out.append(("tool " + t, "not named in ontology.yaml"))
        elif v == "own" or v == "read":
            continue
        elif is_read(v):
            if v["read"] not in o["classes"]:
                out.append(("tool " + t, "read: class %s is not in the ontology" % (v["read"],)))
        elif v == "host":
            if t not in host_tools(plugin_dir, mod):
                out.append(("tool " + t, "host: not a tool its package's bridge names (readings: or told:)"))
        elif isinstance(v, dict) and ("deed" in v or (v.get("by") and v.get("deeds"))):
            pairs = [(v["deed"], v.get("class"))] if "deed" in v else [
                (d.get("deed"), d.get("class") or v.get("class")) if isinstance(d, dict) else (d, v.get("class"))
                for d in v["deeds"].values()]                # a value's deed on the tool's class, or on its own
            for d, c in pairs:
                if d not in o["deeds"]:
                    out.append(("tool " + t, "deed %s is not in the ontology" % d))
                elif c not in o["classes"]:
                    out.append(("tool " + t, "class %s is not in the ontology" % c))
                elif not applies(o, d, c):
                    out.append(("tool " + t, "%s does not apply to %s" % (d, c)))
        else:
            out.append(("tool " + t, "read, {read: CLASS}, own, host, or a deed on a class: %r" % (v,)))
    for t in named:
        if t not in tools:
            out.append(("tool " + t, "named in ontology.yaml, not a tool of plugin.yaml's module"))
    readings = ad.get("readings") or {}
    if reads and not readings:
        out.append(("readings", "it feeds her world, and names none"))
    for r, v in readings.items():
        if v == "own":
            continue
        if (v or {}).get("of"):
            if v["of"] not in o["classes"]:
                out.append(("reading " + r, "class %s is not in the ontology" % v["of"]))
            continue
        q, s = (v or {}).get("quality"), (v or {}).get("sphere")
        if q not in o["qualities"]:
            out.append(("reading " + r, "quality %s is not in the ontology (%s)" % (q, ", ".join(sorted(o["qualities"])))))
        elif s not in o["spheres"]:
            out.append(("reading " + r, "sphere %s (%s)" % (s, ", ".join(sorted(o["spheres"])))))
        elif (q, s) not in o["carriers"]:
            out.append(("reading " + r, "%s %s has no way into her world yet (provides.yaml carriers)" % (q, s)))
    prov = ad.get("provides") or {}
    for s in skills:
        skill = o["skills"].get(s)
        if skill is None:
            out.append(("provides " + s, "not one of her skills (provides.yaml: %s)" % ", ".join(sorted(o["skills"]))))
        elif s not in prov:
            out.append(("provides " + s, "no classes named for it"))
        else:
            for c in prov[s] or []:
                if c not in o["classes"]:
                    out.append(("provides " + s, "class %s is not in the ontology" % c))
                elif not ({c} | o["above"].get(c, set())) & set(skill.get("classes") or []):
                    out.append(("provides " + s, "class %s is not that skill's (%s)" % (c, ", ".join(skill["classes"]))))
    ents = {e: (v or {}).get("class") for e, v in (ad.get("entities") or {}).items()}
    for c, w in (ad.get("watch") or {}).items():
        out += [("watch " + c, why) for why in _watch(o, ents.get(c) or c, w or {}, named)]
    stock = ad.get("stock") or {}
    if not isinstance(stock, dict):
        out.append(("stock", "{CLASS: {read: TOOL, short: FIELD}}: %r" % (stock,)))
        stock = {}
    for c, s in stock.items():
        out += [("stock " + str(c), why) for why in _stock(o, c, s, named)]
    coming = ad.get("coming") or {}
    if not isinstance(coming, dict):
        out.append(("coming", "{CLASS: {read: TOOL, list: FIELD, day: FIELD}}: %r" % (coming,)))
        coming = {}
    for c, s in coming.items():
        out += [("coming " + str(c), why) for why in _coming(o, c, s, named)]
    return name, kind, out


HOST_ARGS = {"$today"}  # what her host fills in a coming: entry's args (her local day)


def _coming(o, cls, s, named):
    """What is wrong with one coming: entry (none: its class has a plans: row, its tool is a read, its fields named)."""
    if not isinstance(s, dict):
        return ["{read: TOOL, list: FIELD, day: FIELD}: %r" % (s,)]
    out = []
    if cls not in o["classes"]:
        out.append("class %s is not in the ontology" % cls)
    elif not ({cls} | o["above"].get(cls, set())) & o["planned"]:
        out.append("%s is no plans: row's class nor below one (provides.yaml: %s)" % (cls, ", ".join(sorted(o["planned"]))))
    if not is_read(named.get(s.get("read"))):
        out.append("read %s is not one of its read tools" % s.get("read"))
    for k in ("list", "day"):
        if not isinstance(s.get(k), str) or not FIELD.match(s[k]):
            out.append("%s %r is not a field of its answer" % (k, s.get(k)))
    if "title" in s and (not isinstance(s["title"], str) or not FIELD.match(s["title"])):
        out.append("title %r is not a field of its answer's entries" % (s["title"],))
    args = s.get("args", {})
    if not isinstance(args, dict):
        out.append("args %r is not a map" % (args,))
    else:
        for k, v in args.items():
            if not isinstance(k, str) or not FIELD.match(k):
                out.append("args: %r is not an argument's name" % (k,))
            elif isinstance(v, (dict, list)) or v is None:
                out.append("args %s: %r is not a plain value" % (k, v))
            elif isinstance(v, str) and v.startswith("$") and v not in HOST_ARGS:
                out.append("args %s: %s is none of her host's (%s)" % (k, v, ", ".join(sorted(HOST_ARGS))))
    extra = sorted(set(s) - {"read", "list", "day", "title", "args"})
    if extra:
        out.append("not read, list, day, title nor args: %s" % ", ".join(map(str, extra)))
    return out


FIELD = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _stock(o, cls, s, named):
    """What is wrong with one stock: entry (none: its supply has a row, its tool is a read, its list is named)."""
    if not isinstance(s, dict):
        return ["{read: TOOL, short: FIELD}: %r" % (s,)]
    out = []
    if cls not in o["classes"]:
        out.append("class %s is not in the ontology" % cls)
    elif not ({cls} | o["above"].get(cls, set())) & o["supplies"]:
        out.append("%s is no stocks: row's supply nor below one (provides.yaml: %s)" % (cls, ", ".join(sorted(o["supplies"]))))
    if not is_read(named.get(s.get("read"))):
        out.append("read %s is not one of its read tools" % s.get("read"))
    if not isinstance(s.get("short"), str) or not FIELD.match(s["short"]):
        out.append("short %r is not a field of its answer" % (s.get("short"),))
    extra = sorted(set(s) - {"read", "short"})
    if extra:
        out.append("not read nor short: %s" % ", ".join(map(str, extra)))
    return out


def _watch(o, cls, w, named):
    """What is wrong with one watch: entry (none: it is whole and tied)."""
    out = []
    if cls not in o["classes"]:
        out.append("class %s is not in the ontology" % cls)
    if not is_read(named.get(w.get("read"))):
        out.append("read %s is not one of its read tools" % w.get("read"))
    for k in ("time", "yes_when", "variable", "edge"):
        if not w.get(k):
            out.append("no " + k)
    m = re.fullmatch(r"(\w+)\((\w+),(\w+)\)", (w.get("edge") or "").replace(" ", ""))
    if w.get("edge") and not m:
        out.append("edge %s is not pred(class, sphere)" % w["edge"])
    elif m:
        if m.group(1) not in o["edges"]:
            out.append("edge %s is not one of the ontology's (%s)" % (m.group(1), ", ".join(sorted(o["edges"]))))
        if m.group(2) not in o["classes"]:
            out.append("edge's class %s is not in the ontology" % m.group(2))
        if m.group(3) not in o["spheres"]:
            out.append("edge's sphere %s (%s)" % (m.group(3), ", ".join(sorted(o["spheres"]))))
    if w.get("going") and w["going"] not in o["classes"]:
        out.append("going %s is not in the ontology" % w["going"])
    return out


def read_by(plugin_dir):
    """The (quality, sphere) pairs its adapter says it reads."""
    path = os.path.join(plugin_dir, "ontology.yaml")
    if not os.path.exists(path):
        return set()
    rs = (yaml.safe_load(open(path)) or {}).get("readings") or {}
    return {(v["quality"], v.get("sphere")) for v in rs.values() if isinstance(v, dict) and v.get("quality")}


def main(argv):
    strict = "--strict" in argv
    dirs = [a for a in argv if not a.startswith("--")]
    if not dirs:
        print(__doc__)
        return 2
    o, untied, read = ontology(), 0, set()
    for d in dirs:
        name, kind, out = check(d, o)
        print("%-4s %-18s %s" % ("tied" if not out else "OPEN", name, kind))
        for what, why in out:
            print("       %-28s %s" % (what, why))
        untied += len(out)
        read |= read_by(d)
    print("%d plugins, %d untied" % (len(dirs), untied))
    unread = sorted(o["qualities"] - {q for q, _ in read})
    if unread:
        print("qualities none of them reads: " + ", ".join(unread))
    return 1 if strict and untied else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
