"""Where a unit of hers is: at the root of the ontology (classes, the tree the cut writes) or one group down
(behavior/agency, policy/security). Found by its own NAME/NAME.llp, so a unit may move between groups and nothing
that reads it changes; her hosts find it the same way (nina-live core/units.go, metis-runtime ontolink)."""
import glob
import os


def at(root, name):
    """→ the unit's directory relative to the root (NAME, or GROUP/NAME); NAME itself when there is none."""
    if os.path.exists(os.path.join(root, name, name + ".llp")):
        return name
    hits = sorted(glob.glob(os.path.join(root, "*", name, name + ".llp")))
    return os.path.relpath(os.path.dirname(hits[0]), root) if hits else name


def path(root, name, *rest):
    return os.path.join(root, at(root, name), *rest)


VOCABULARY = {"logic", "layers", "cuts", "fixture"}   # the united vocabulary's own folders (VOCABULARY.md)


def module(d):
    """A module of the united vocabulary (its own file declares the four abstract types): not a unit of hers."""
    f = os.path.join(d, os.path.basename(d) + ".llp")
    if not os.path.exists(f):
        return False
    with open(f) as h:
        return any(line.startswith("types (class property value datatype).") for line in h)


def files(root):
    """→ every .llp of her units under root (her rules and facts: the root's units and the groups'), sims, builds and
    tests left out, and the vocabulary's modules and folders, whose relations are not hers."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "**", "*.llp"), recursive=True)):
        parts = os.path.relpath(p, root).split(os.sep)
        if {"sim", "build", "scenarios", "testdata"} & set(parts[:-1]) or parts[0] in VOCABULARY:
            continue
        if parts[-1] in ("terms.llp", "world.llp") and len(parts) <= 2:
            continue
        if any(module(os.path.join(root, *parts[:i])) for i in range(1, len(parts))):
            continue
        out.append(p)
    return out
