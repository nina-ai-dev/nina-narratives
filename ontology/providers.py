#!/usr/bin/env python3
"""providers.py: is each plugin tied to the ontology? (methodology/ONTOLOGY-FIRST.md, step 1)

  ontology/providers.py PLUGIN_DIR...            # a report; exit 0
  ontology/providers.py --strict PLUGIN_DIR...   # exit 1 when anything is untied or wrong
  ontology/providers.py --interface [SKILL...]   # her skills as interfaces: what a provider of each bridges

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

A class named anywhere in it is one of hers, one of its own (classes:), or any class of the united vocabulary
(the united vocabulary: about 5,000, a luminaire, a ceiling fan, a bus stop). A vocabulary class is judged as the one class
of hers it reduces to (classes/above.tsv, derived by ontology/tools/cut.py): what it serves (a luminaire: lighting,
so a deed on it is that deed on lighting), else the nearest class of hers above it (a bus stop: stop). The report
says how each was judged; her host does the same when it asks her rules (nina-live app/adapter.go).

Checked against ontology/: a class, a deed and a quality exist; the deed applies to the class or one above it; every
tool of plugin.yaml's module is named (host: only a tool its package's host.yaml names, readings: or told:); a skill it provides is one of hers (provides.yaml) and its classes are that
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402  (where a unit is: ontology/units.py)

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


def _type(path, name):
    m = re.search(r"type\s+%s\s*\{([^}]*)\}" % name, open(path).read())
    return set(m.group(1).split()) if m else set()


def ontology(root=HERE, table=None):
    """Its classes, each class's ancestors, deeds, what a deed applies to, qualities and spheres."""
    cf = os.path.join(root, "classes", "facts.llp")
    af = units.path(root, "activity", "facts.llp")
    qf = units.path(root, "qualities", "facts.llp")
    up = {}
    # her tree, and beside it the classes only a car has (classes/car.llp, a part of the same cut: tools/cut.py)
    tree = "".join(open(p).read() for p in (cf, os.path.join(root, "classes", "car.llp")) if os.path.exists(p))
    for a, b in re.findall(r"\b(?:sub_class|is_a)\(\s*(\w+)\s*,\s*(\w+)\s*\)", tree):
        up.setdefault(a, set()).add(b)

    def above(c, seen=None):
        seen = seen if seen is not None else set()
        for p in up.get(c, ()):
            if p not in seen:
                seen.add(p)
                above(p, seen)
        return seen

    classes = _type(cf, "class")
    # a class only a plugin's port brings (type ported < class {…}) is hers wherever a port reaches it: a skill may name it
    for m in re.finditer(r"type\s+\w+\s*<\s*\w+\s*\{([^}]*)\}", tree):
        classes |= set(m.group(1).split())
    table = yaml.safe_load(open(table or os.path.join(root, "provides.yaml"))) or {}
    ups = {c: above(c) for c in classes}
    judged = {}   # a class of the united vocabulary → the class of hers it is judged as (what it serves, else above it)
    tsv = os.path.join(root, "classes", "above.tsv")
    for line in open(tsv).read().splitlines() if os.path.exists(tsv) else ():
        c, up_, sv = (line.split("\t") + ["", ""])[:3]
        for row in (sv.split(), up_.split()):
            if row:
                if len(row) == 1 and row[0] in classes:
                    judged[c] = row[0]
                    ups[c] = set(up_.split()) | {row[0]} | set().union(*(ups.get(x, set()) for x in up_.split() + row))
                break
    return {
        "judged": judged,
        "provides": table,
        "skills": table.get("skills") or {},
        "carriers": {(c["quality"], c["sphere"]) for c in table.get("carriers") or []},
        "supplies": {s["supply"] for s in table.get("stocks") or []},
        "planned": {p["class"] for p in table.get("plans") or []},
        "classes": classes | set(judged),
        "hers": classes,
        "above": ups,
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
    """The tools its package names for her host (module.package's dir: host.yaml's readings: and told:)."""
    pkg = mod.get("package") or {}
    path = os.path.join(plugin_dir, str(pkg.get("dir") or ""), "host.yaml")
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
            out.append((c, "is a class of hers already: name its deeds on it, not a class of its own" if c in o.get("hers", o["classes"])
                        else "is a class of the vocabulary already (judged as %s): name it, not a class of its own" % o["judged"][c]))
        elif not re.fullmatch(r"[a-z][a-z0-9_]*", str(c)):
            out.append((c, "a name of lower-case letters, digits and _"))
        elif parent not in o["classes"]:
            out.append((c, "its parent %s is not in the ontology nor in the vocabulary" % (parent,)))
        else:
            mine[c] = parent
    if not mine:
        return o, out
    above = dict(o["above"])
    for c, parent in mine.items():
        above[c] = {parent} | o["above"].get(parent, set())
    return dict(o, classes=o["classes"] | set(mine), above=above), out


def named_classes(ad):
    """Every class an adapter names, wherever it names one."""
    out = set((ad.get("classes") or {}).values()) if isinstance(ad.get("classes"), dict) else set()
    out |= {(v or {}).get("class") for v in (ad.get("entities") or {}).values()}
    for v in (ad.get("tools") or {}).values():
        if isinstance(v, dict):
            out |= {v.get("read"), v.get("class")}
            out |= {d.get("class") for d in (v.get("deeds") or {}).values() if isinstance(d, dict)}
    out |= {v.get("of") for v in (ad.get("readings") or {}).values() if isinstance(v, dict)}
    for cs in (ad.get("provides") or {}).values():
        out |= set(cs or [])
    for k in ("watch", "stock", "coming"):
        if isinstance(ad.get(k), dict):
            out |= set(ad[k])
    out |= {w.get("going") for w in (ad.get("watch") or {}).values() if isinstance(w, dict)}
    return {c for c in out if isinstance(c, str)}


def judged_as(plugin_dir, o):
    """The vocabulary classes its adapter names, each with the class of hers it is judged as."""
    path = os.path.join(plugin_dir, "ontology.yaml")
    if not os.path.exists(path):
        return []
    return sorted((c, o["judged"][c]) for c in named_classes(yaml.safe_load(open(path)) or {}) if c in o["judged"])


def interface(o, skill):
    """A skill of hers as an interface: what a provider bridges, all of it read from the ontology's own tables.
    -> lines."""
    sk = o["skills"][skill]
    out = ["%s" % skill, "  port      %s" % sk.get("port", "-")]
    for c in sk.get("classes") or []:
        deeds = sorted(d for d in o["deeds"] if applies(o, d, c))
        n = sum(1 for v, j in o["judged"].items() if j == c or c in o["above"].get(j, set()))
        out.append("  class     %-22s deeds that apply: %s%s" % (c, ", ".join(deeds) or "none (read only)",
                                                               "; %d vocabulary classes are judged as it or one below" % n if n else ""))
    for d, c in sk.get("deeds") or []:
        out.append("  carries   %s %s" % (d, c))
    t = o["provides"]
    rows = lambda kind: [r for r in t.get(kind) or [] if r.get("skill") == skill]
    for r in rows("carriers"):
        out.append("  reads in  %s %s: a device of the home's map (%s), observed by %s" % (r["quality"], r["sphere"], r["map"], r["observed_by"]))
    for r in rows("occurrences"):
        out.append("  reads in  at(%s, %s): from the member %s" % (r["class"], r["sphere"], r["reads"]["member"]))
    for r in rows("stocks"):
        out.append("  reads in  %s: a provider's stock: entry (edges %s)" % (r["supply"], ", ".join(r["edges"].values())))
    for r in rows("plans"):
        out.append("  reads in  %s(%s): a provider's coming: entry" % (r["reading"], r["class"]))
    for r in rows("advice"):
        out.append("  idea      %s %s, from the member %s's rule %s" % (r["deed"], r["class"], r["member"], r["rule"]))
    return out


def table_flaws(o):
    """What is wrong in her own skills table (provides.yaml): a skill's class or deed that is not hers, a deed it
    carries that does not apply, a port row (carriers, stocks, plans, occurrences, advice) of no skill."""
    out = []
    for name, sk in o["skills"].items():
        for c in sk.get("classes") or []:
            if c not in o["hers"]:
                out.append("skill %s: class %s is not hers" % (name, c))
        for d, c in sk.get("deeds") or []:
            if d not in o["deeds"] or c not in o["hers"]:
                out.append("skill %s: %s %s is no deed on a class of hers" % (name, d, c))
            elif not applies(o, d, c):
                out.append("skill %s: %s does not apply to %s" % (name, d, c))
    for kind in ("carriers", "stocks", "plans", "occurrences", "advice"):
        for r in o["provides"].get(kind) or []:
            if r.get("skill") not in o["skills"]:
                out.append("%s: a row of no skill of hers: %r" % (kind, r.get("skill")))
    return out


def from_port(plugin_dir, tools, skills, o):
    """A plugin whose adapter is its port (nina-live skills/nina/plugin-writing 4d: port.llp and its port.rows, in place
    of ontology.yaml): the compiler has checked its classes and deeds against hers, ports.check what an adapter says;
    here, that each of its module's own tools is named in the port once (a verb, or a verb's command), none named that
    is not one, and each skill its plugin.yaml provides has its classes, each that skill's."""
    import ports
    out = [("port", w) for w in ports.check(ports.read(plugin_dir), plugin_dir, o)]
    b = ports.read(plugin_dir)
    named = {(v.get("cmd") or k) for part in ("own", "offers") for k, v in (b.get(part) or {}).items()}
    for t in tools:
        if t not in named:
            out.append(("tool " + t, "not named in its port"))
    for t in sorted(named - set(tools)):
        out.append(("tool " + t, "named in its port, not a tool of plugin.yaml's module"))
    prov = b.get("provides") or {}
    for s in skills:
        skill = o["skills"].get(s)
        if skill is None:
            out.append(("provides " + s, "not one of her skills (provides.yaml: %s)" % ", ".join(sorted(o["skills"]))))
        elif s not in prov:
            out.append(("provides " + s, "no classes named for it"))
        else:
            for c in prov[s] or []:
                if not ({c} | o["above"].get(c, set())) & set(skill.get("classes") or []):
                    out.append(("provides " + s, "class %s is not that skill's (%s)" % (c, ", ".join(skill["classes"]))))
    return out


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
    if not os.path.exists(path) and os.path.exists(os.path.join(plugin_dir, "port.rows")):
        return name, kind, from_port(plugin_dir, tools, skills, o)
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
                out.append(("tool " + t, "host: not a tool its package's host.yaml names (readings: or told:)"))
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
    """The (quality, sphere) pairs its adapter says it reads: ontology.yaml's readings, or, for a plugin whose adapter
    is its port, its port's reads_as values and the readings it observes (ports.read)."""
    path = os.path.join(plugin_dir, "ontology.yaml")
    if os.path.exists(path):
        rs = (yaml.safe_load(open(path)) or {}).get("readings") or {}
        return {(v["quality"], v.get("sphere")) for v in rs.values() if isinstance(v, dict) and v.get("quality")}
    if not os.path.exists(os.path.join(plugin_dir, "port.rows")):
        return set()
    import ports
    b = ports.read(plugin_dir)
    rs = list((b.get("values") or {}).values()) + list((b.get("observes") or {}).values())
    return {(v["quality"], v.get("sphere")) for v in rs if isinstance(v, dict) and v.get("quality")}


def main(argv):
    strict = "--strict" in argv
    # --provides FILE: the skills and carriers of another composition (the car's: s-6cc9d47a), in place of hers
    # (provides.yaml), in the same form; everything else (classes, qualities, ports) stays the one ontology's
    table = None
    if "--provides" in argv:
        i = argv.index("--provides")
        if i + 1 >= len(argv):
            print("--provides needs a file")
            return 2
        table, argv = argv[i + 1], argv[:i] + argv[i + 2:]
        if not os.path.exists(table):
            print("no skills table at %s" % table)
            return 2
    dirs = [a for a in argv if not a.startswith("--")]
    if "--interface" in argv:
        o = ontology(table=table)
        unknown = [s for s in dirs if s not in o["skills"]]
        if unknown:
            print("not a skill of hers: %s (%s)" % (", ".join(unknown), ", ".join(sorted(o["skills"]))))
            return 2
        for s in dirs or sorted(o["skills"]):
            print("\n".join(interface(o, s)))
        return 0
    if not dirs:
        print(__doc__)
        return 2
    o, untied, read = ontology(table=table), 0, set()
    for d in dirs:
        name, kind, out = check(d, o)
        print("%-4s %-18s %s" % ("tied" if not out else "OPEN", name, kind))
        for what, why in out:
            print("       %-28s %s" % (what, why))
        for c, j in judged_as(d, o):
            print("       %-28s judged as %s" % ("class " + c, j))
        untied += len(out)
        read |= read_by(d)
    print("%d plugins, %d untied" % (len(dirs), untied))
    unread = sorted(o["qualities"] - {q for q, _ in read})
    if unread:
        print("qualities none of them reads: " + ", ".join(unread))
    return 1 if strict and untied else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
