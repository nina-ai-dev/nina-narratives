#!/usr/bin/env python3
"""Run the ontology's trace scripts in the metis REPL (metispy), one domain at a time or all.

A trace is a script of REPL commands (`assert`, `run`, `retract`, `state`; `%` starts a comment) beside the world it
is loaded into: ontology/<domain>/sim/world.llp is that domain with only the domains it needs, ontology/sim/world.llp
is all of them. The script's last `state` is compared with the recorded <name>.out, for each seed.

    ontology/pysim.py                 every domain, then the composed traces
    ontology/pysim.py influence       one domain (or `all` for ontology/sim)
    ontology/pysim.py plugins/kitchen/sim       any folder with a world.llp and traces (a plugin's)
    ontology/pysim.py --update ...    record what the traces give now (review the diff before committing it)
    metis ontology/influence/sim/world.llp < ontology/influence/sim/01-....repl      by hand

METIS: the metis shell (default: metis-agent's, in the sibling perotheia-packages).
"""
import glob, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = "classes qualities evidence activity influence remedy agency meaning".split()
SEEDS = (1, 2, 3)


def metis():
    if os.environ.get("METIS"):
        return os.environ["METIS"]
    for up in ("..", "../..", "../../.."):
        p = os.path.join(HERE, up, "perotheia-packages", "metis-agent", "py", ".venv", "bin", "metis")
        if os.path.exists(p):
            return os.path.abspath(p)
    p = os.path.expanduser("~/repo/perotheia-packages/metis-agent/py/.venv/bin/metis")
    return p if os.path.exists(p) else "metis"


def final_state(world, script, seed):
    # from the world's own folder: the shell looks for packages around where it is started
    out = subprocess.run([metis(), os.path.basename(world), "--seed", str(seed)], input=open(script).read(), capture_output=True, text=True,
                         cwd=os.path.dirname(world)).stdout
    blocks = re.findall(r"llp> stage \([^)]*\)\n((?:  .*\n)*)", out)
    if not blocks:
        return None, out[-400:]
    atoms = []
    for a in blocks[-1].split():
        name, _, n = a.partition(":") if re.search(r":\d+$", a) else (a, "", "1")
        atoms.append(f"{name} {n or 1}")
    return sorted(atoms), ""


def run(folder, update):
    world, bad, n = os.path.join(folder, "world.llp"), 0, 0
    for script in sorted(glob.glob(os.path.join(folder, "*.repl"))):
        n += 1
        got = [final_state(world, script, s) for s in SEEDS]
        name, want_p = os.path.relpath(script), script[:-5] + ".out"
        if got[0][0] is None:
            print(f"  FAIL  {name}: no state printed (does the script end with `state`?) {got[0][1]!r}"); bad += 1; continue
        if any(g[0] != got[0][0] for g in got):
            print(f"  FAIL  {name}: the seeds disagree"); bad += 1; continue
        text = "".join(a + "\n" for a in got[0][0])
        if update:
            open(want_p, "w").write(text)
        want = open(want_p).read() if os.path.exists(want_p) else None
        if want != text:
            bad += 1
            print(f"  FAIL  {name}" + (": no recorded .out (run with --update, then review it)" if want is None else
                  "\n        gone: " + ", ".join(sorted(set(want.split("\n")) - set(text.split("\n")))) + "\n        new:  " + ", ".join(sorted(set(text.split("\n")) - set(want.split("\n"))))))
        else:
            title = open(script).readline().lstrip("% ").strip()
            print(f"  pass  {os.path.basename(script):44} {title}")
    return n, bad


def main():
    args = [a for a in sys.argv[1:] if a != "--update"]
    update = "--update" in sys.argv
    which = args or ORDER + ["all"]
    total = failed = 0
    for d in which:
        folder = os.path.join(HERE, "sim") if d == "all" else d if os.path.exists(os.path.join(d, "world.llp")) else os.path.join(HERE, d, "sim")
        print(f"{d}:")
        n, bad = run(folder, update)
        if not n:
            print("  (no traces: its relations are checked by ontology/check.py and through the domains that need it)")
        total, failed = total + n, failed + bad
    print(f"\n{total} traces, {len(SEEDS)} seeds each: {'ALL PASS' if not failed else str(failed) + ' FAIL'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
