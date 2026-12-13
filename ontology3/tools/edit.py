#!/usr/bin/env python3
"""ontology3: the changes to the modules' facts that are tedious by hand, done in the files' own form.

A module's facts.llp is kept by hand: a term's declaration, then what is stated of it. This rewrites the files after
a change that touches many places, and keeps the form (a term a block, its statements sorted and wrapped) and the
layers (a statement stands with the term of the highest group it names, under that term's block).

    ontology3/tools/edit.py tidy            every facts.llp in its form, each `% needs:` as its statements say
    ontology3/tools/edit.py apply FILE      the changes of FILE, one a line, then tidy:

        module GROUP NAME what it holds          a new module
        term TYPE NAME MODULE                    a new term (TYPE: class property value datatype)
        rename OLD NEW                           a term's name, wherever it stands
        move NAME MODULE                         a term to another module
        note NAME why it is so                   a comment line above the term (the files keep them: `% …` lines
                                                 above a declaration are that term's)
        say REL(A, B).                           a statement (placed by the layers)
        unsay REL(A, B).                         take a statement back
        # a comment

Run tools/terms.py and check.py after it: this derives no instance and checks nothing but that terms are declared.
"""
import collections, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
O3 = os.path.dirname(HERE)
sys.path.insert(0, O3)
sys.path.insert(0, HERE)
import terms  # noqa: E402

TYPES = terms.TYPES
WIDTH = terms.WIDTH
HEAD = {"class": "% ── classes, each under its parent ──", "property": "% ── properties ──", "value": "% ── values ──",
        "datatype": "% ── datatypes ──"}
FACT = re.compile(r"(\w+)\(([^()]*)\)\.")


class Vocabulary:
    def __init__(self, root=O3):
        self.root = root
        self.sig = terms.signatures(root)
        self.at, self.layer = terms.where(root)
        self.head = {}                                   # module → the lines before its first term
        self.order = {m: {t: [] for t in TYPES} for m in self.at}   # module → type → its terms, in the file's order
        self.kind, self.home = {}, {}
        self.stm = collections.defaultdict(list)         # term → the statements under it
        self.note = collections.defaultdict(list)        # term → the comment lines above it (why it is so)
        self.new = []                                    # terms to be put in their place when written
        for m in self.at:
            cur, body, pending = None, False, []
            head = []
            for line in open(os.path.join(root, self.at[m], "facts.llp")).read().splitlines():
                if line.startswith("% ──"):
                    body = True
                    continue
                if body and not line.strip():
                    continue
                if body and line.startswith("%"):    # a note: it belongs to the term declared next
                    pending.append(line)
                    continue
                if not body and not re.match(r"(class|property|value|datatype)\(", line):
                    head.append(line)
                    continue
                body = True
                facts = [(p, tuple(x.strip() for x in a.split(","))) for p, a in FACT.findall(line.split("%")[0])]
                if not line.startswith(" "):
                    t, (x,) = facts[0]
                    if x in self.kind:
                        sys.exit(f"{x}: declared in {self.home[x]} and in {m}")
                    cur = x
                    self.note[x], pending = pending, []
                    self.kind[x], self.home[x] = t, m
                    self.order[m][t].append(x)
                    facts = facts[1:]
                self.stm[cur] += facts
            while head and not head[-1].strip():
                head.pop()
            self.head[m] = head

    def named(self, stmt):
        p, a = stmt
        if p not in self.sig:
            sys.exit(f"{p}: no relation of the logic member")
        out = [x for x, t in zip(a, self.sig[p]) if t in TYPES]
        for x, t in zip(a, self.sig[p]):
            if t in TYPES and self.kind.get(x) != t:
                sys.exit(f"{p}({', '.join(a)}): {x} is " + (f"a {self.kind[x]}, not a {t}" if x in self.kind else "not declared"))
        return out

    def place(self):
        """Each statement under the term it belongs with: the block it stands in, if that term is of the highest group
        the statement names; else the first term of the highest group that it names."""
        stm = collections.defaultdict(list)
        for x, rows in self.stm.items():
            for s in rows:
                named = self.named(s)
                hi = max(self.layer[self.home[y]] for y in named)
                target = x if x in named and self.layer[self.home[x]] == hi else next(y for y in named if self.layer[self.home[y]] == hi)
                if s not in stm[target]:
                    stm[target].append(s)
        self.stm = stm

    def write(self):
        self.place()
        for x in self.new:   # a new class after its parent, where the parent is in its module; else at the end
            sec = self.order[self.home[x]][self.kind[x]]
            parents = [a[1] for p, a in self.stm[x] if p == "sub_class" and a[0] == x and a[1] in sec]
            if parents:
                sec.insert(sec.index(parents[0]) + 1, x)
            else:
                sec.append(x)
        self.new = []
        changed = 0
        for m, d in self.at.items():
            out = list(self.head[m]) + [""]
            first = True
            for t in TYPES:
                if not self.order[m][t]:
                    continue
                if not first:
                    out.append("")
                first = False
                out.append(HEAD[t])
                for x in self.order[m][t]:
                    out += self.note.get(x, [])
                    parts = [f"{t}({x})."] + sorted(f"{p}({', '.join(a)})." for p, a in self.stm[x])
                    cur = ""
                    for s in parts:
                        if cur and len(cur) + 1 + len(s) > WIDTH:
                            out.append(cur)
                            cur = "  " + s
                        else:
                            cur = (cur + " " + s) if cur else s
                    out.append(cur)
            text = "\n".join(out) + "\n"
            path = os.path.join(self.root, d, "facts.llp")
            if not os.path.exists(path) or open(path).read() != text:
                open(path, "w").write(text)
                changed += 1
            needs = {self.home[y] for t in TYPES for x in self.order[m][t] for s in self.stm[x] for y in self.named(s)} - {m}
            path = os.path.join(self.root, d, m + ".llp")
            unit = open(path).read()
            line = "% needs: logic" + "".join(" " + n for n in self.at if n in needs)
            if not re.search(r"^% needs: .*$", unit, re.M):
                sys.exit(f"{path}: no `% needs:` line")
            if re.search(r"^% needs: .*$", unit, re.M).group(0) != line:
                open(path, "w").write(re.sub(r"^% needs: .*$", line, unit, flags=re.M))
                changed += 1
        return changed

    # ── the changes ──
    def module(self, group, name, holds):
        if name in self.at:
            sys.exit(f"{name}: there is such a module")
        d = os.path.join(group, name)
        os.makedirs(os.path.join(self.root, d), exist_ok=True)
        open(os.path.join(self.root, d, name + ".llp"), "w").write(
            f"% ontology3/{d}: {holds}.\n"
            "% Its terms and what is stated of them are in facts.llp; the rules that read them are the logic member's, over\n"
            "% the four abstract types an instance completes (sim/world.llp: this module alone).\n"
            f"% needs: logic\ncatalog o3_{name} 1.\ntypes (class property value datatype).\n")
        self.at, self.layer = terms.where(self.root)
        self.head[name] = [f"% ontology3/{d}: {holds}. Each term it declares, and what is stated of it.", f"catalog o3_{name}_facts 1."]
        self.order[name] = {t: [] for t in TYPES}

    def term(self, t, x, m):
        if x in self.kind:
            sys.exit(f"{x}: there is such a {self.kind[x]}, in {self.home[x]}")
        if t not in TYPES or m not in self.at:
            sys.exit(f"term {t} {x} {m}: no such type or module")
        self.kind[x], self.home[x] = t, m
        self.new.append(x)

    def rename(self, old, new):
        if old not in self.kind or new in self.kind:
            sys.exit(f"rename {old} {new}: {old} is not a term, or {new} is one")
        self.kind[new], self.home[new] = self.kind.pop(old), self.home.pop(old)
        sec = self.order[self.home[new]][self.kind[new]]
        sec[sec.index(old)] = new
        self.stm[new] = self.stm.pop(old, [])
        self.note[new] = self.note.pop(old, [])
        for x in list(self.stm):
            self.stm[x] = [(p, tuple(new if y == old else y for y in a)) for p, a in self.stm[x]]

    def move(self, x, m):
        if x not in self.kind or m not in self.at:
            sys.exit(f"move {x} {m}: no such term or module")
        self.order[self.home[x]][self.kind[x]].remove(x)
        self.home[x] = m
        self.new.append(x)

    def say(self, stmt):
        named = self.named(stmt)
        if not any(stmt in rows for rows in self.stm.values()):
            self.stm[named[0]].append(stmt)

    def unsay(self, stmt):
        hit = False
        for x in self.stm:
            if stmt in self.stm[x]:
                self.stm[x].remove(stmt)
                hit = True
        if not hit:
            sys.exit(f"unsay {stmt[0]}({', '.join(stmt[1])}): nobody says it")


def apply(v, path):
    for n, line in enumerate(open(path).read().splitlines(), 1):
        line = line.strip() if line.lstrip().startswith("note ") else line.split("#")[0].strip()
        if not line:
            continue
        verb, _, rest = line.partition(" ")
        if verb in ("say", "unsay"):
            m = FACT.fullmatch(rest.strip())
            if not m:
                sys.exit(f"{path}:{n}: not a statement: {rest}")
            getattr(v, verb)((m.group(1), tuple(x.strip() for x in m.group(2).split(","))))
        elif verb == "module":
            g, name, holds = rest.split(" ", 2)
            v.module(g, name, holds)
        elif verb == "note":
            x, _, text = rest.partition(" ")
            if x not in v.kind:
                sys.exit(f"{path}:{n}: note {x}: no such term")
            v.note[x].append("% " + text.strip())
        elif verb in ("term", "rename", "move"):
            getattr(v, verb)(*rest.split())
        else:
            sys.exit(f"{path}:{n}: {verb}?")


def main():
    v = Vocabulary()
    if len(sys.argv) == 3 and sys.argv[1] == "apply":
        apply(v, sys.argv[2])
    elif sys.argv[1:] != ["tidy"]:
        print(__doc__)
        return 2
    print(f"{len(v.kind)} terms; {v.write()} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
