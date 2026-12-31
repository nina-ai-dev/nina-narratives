#!/usr/bin/env python3
"""Run the ontology's trace scripts in the metis REPL (metispy), one domain at a time or all.

A trace is a script of REPL commands (`assert`, `run`, `retract`, `state`; `%` starts a comment) beside the world it
is loaded into: ontology/<domain>/sim/world.llp is that domain with only the domains it needs, ontology/sim/world.llp
is all of them. The script's last `state` must match a complete recorded result for each seed. A trace that
allows a weighted choice records its permitted states in <name>.out, separated by a line containing only `---`.

    ontology/pysim.py                 every domain, then the composed traces
    ontology/pysim.py influence       one domain (or `all` for ontology/sim)
    ontology/pysim.py plugins/kitchen/sim       any folder with a world.llp and traces (a plugin's)
    ontology/pysim.py --update ...    record what the traces give now (review the diff before committing it)
    metis ontology/behavior/influence/sim/world.llp < ontology/behavior/influence/sim/01-....repl      by hand

METIS: the metis shell (default: metis-agent's, in the sibling perotheia-packages).
"""
import glob, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402  (where a unit is: ontology/units.py)

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = "classes qualities evidence activity influence remedy dialogue agency meaning security authority driving pursuit attention again pick reach".split()
SEEDS = (1, 2, 3)


def every_unit():
    """ORDER, then every other unit that has traces. A fixed list alone missed ten units (159 traces) by 2026-12-31."""
    have = {os.path.basename(os.path.dirname(os.path.dirname(p))) for g in ("*", "*/*")
            for p in glob.glob(os.path.join(HERE, g, "sim", "*.repl"))} - {os.path.basename(HERE)}
    return ORDER + sorted(have - set(ORDER))


def metis():
    if os.environ.get("METIS"):
        return os.environ["METIS"]
    # beside the Python that runs this (CI's venv, the pinned one): its metis-agent's shell
    p = os.path.join(os.path.dirname(sys.executable), "metis")
    if os.path.exists(p):
        return p
    for up in ("..", "../..", "../../.."):
        p = os.path.join(HERE, up, "perotheia-packages", "metis-agent", "py", ".venv", "bin", "metis")
        if os.path.exists(p):
            return os.path.abspath(p)
    p = os.path.expanduser("~/repo/perotheia-packages/metis-agent/py/.venv/bin/metis")
    return p if os.path.exists(p) else "metis"


def replay(world, script):
    # From the world's own folder: the shell looks for packages around where it is started.
    return subprocess.run([metis(), os.path.basename(world)], input=script, capture_output=True, text=True,
                          cwd=os.path.dirname(world))


def state_from(output):
    blocks = re.findall(r"llp> stage (?:\([^)]*\)|\w+)\n((?:  .*\n)*)", output)
    if not blocks:
        return None, output[-400:]
    atoms = []
    for a in blocks[-1].split():
        name, _, n = a.partition(":") if re.search(r":\d+$", a) else (a, "", "1")
        atoms.append(f"{name} {n or 1}")
    return sorted(atoms), ""


def final_state(world, script, seed):
    with open(script) as source:
        result = replay(world, f"seed {seed}\n" + source.read())
    return state_from(result.stdout or result.stderr)


def trace_states(world, scripts):
    # Load and ground the world once. Each trial resets its state, plugin and sampler seed.
    trials = []
    for script in scripts:
        with open(script) as source:
            commands = source.read()
        trials.extend(f"reset\nseed {seed}\n{commands.rstrip()}\n" for seed in SEEDS)
    result = replay(world, "".join(trials))
    sections = re.split(r"llp> seed \d+\n", result.stdout)[1:]
    if result.returncode or len(sections) != len(trials):
        return [(None, (result.stderr or result.stdout)[-400:])] * len(trials)
    # The reset command prints the next trial's initial state. Keep only the trace's output.
    return [state_from(section.rsplit("llp> stage ", 1)[0]) if i < len(sections) - 1 else state_from(section)
            for i, section in enumerate(sections)]


def run(folder, update):
    world = os.path.join(folder, "world.llp")
    scripts = sorted(glob.glob(os.path.join(folder, "*.repl")))
    if not scripts:
        return 0, 0
    states = trace_states(world, scripts)
    bad = 0
    for i, script in enumerate(scripts):
        got = states[i * len(SEEDS):(i + 1) * len(SEEDS)]
        name, want_p = os.path.relpath(script), script[:-5] + ".out"
        want = open(want_p).read() if os.path.exists(want_p) else None
        permitted = [] if want is None else want.split("---\n")
        if update and len(permitted) <= 1 and got[0][0] is not None and all(g == got[0] for g in got):
            want = "".join(a + "\n" for a in got[0][0])
            open(want_p, "w").write(want)
            permitted = [want]
        for seed, (atoms, error) in zip(SEEDS, got):
            text = "".join(a + "\n" for a in atoms) if atoms is not None else None
            if atoms is None:
                print(f"  FAIL  {name}, seed {seed}: no state printed {error!r}")
            elif want is None:
                print(f"  FAIL  {name}: no recorded .out (run with --update, then review it)")
            elif text not in permitted:
                closest = min(permitted, key=lambda p: len(set(p.splitlines()) ^ set(atoms)))
                gone = ", ".join(sorted(set(closest.splitlines()) - set(atoms)))
                new = ", ".join(sorted(set(atoms) - set(closest.splitlines())))
                print(f"  FAIL  {name}, seed {seed}\n        gone: {gone}\n        new:  {new}")
            else:
                continue
            bad += 1
            break
        else:
            title = open(script).readline().lstrip("% ").strip()
            print(f"  pass  {os.path.basename(script):44} {title}")
    return len(scripts), bad


def main():
    args = [a for a in sys.argv[1:] if a != "--update"]
    update = "--update" in sys.argv
    which = args or every_unit() + ["all"]
    total = failed = 0
    for d in which:
        folder = os.path.join(HERE, "sim") if d == "all" else d if os.path.exists(os.path.join(d, "world.llp")) else units.path(HERE, d, "sim")
        print(f"{d}:")
        n, bad = run(folder, update)
        if not n:
            print("  (no traces: its relations are checked by ontology/check.py and through the domains that need it)")
        total, failed = total + n, failed + bad
        if d in every_unit():  # a unit's fixtures beside its traces (sim/<fixture>/world.llp: facts that are not her knowledge)
            for sub in sorted(glob.glob(os.path.join(folder, "*", "world.llp"))):
                print(f"{d} {os.path.basename(os.path.dirname(sub))} (a fixture):")
                n, bad = run(os.path.dirname(sub), update)
                total, failed = total + n, failed + bad
    print(f"\n{total} traces, {len(SEEDS)} seeds each: {'ALL PASS' if not failed else str(failed) + ' FAIL'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
