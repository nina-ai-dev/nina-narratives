"""The least model of the united vocabulary's Horn rules (logic/logic.llp, read as written) over the modules' facts: semi-naive,
bottom-up. It is what the rules mean where a top-down reading with a depth bound cannot finish on a vocabulary this
size; check.py compares the two, and metisc's grounding, on the fixture. No rule lives here: change logic.llp, not
this file. It reads no types: check.py's declarations section says every constant is of the type its place asks.
"""
import collections, os, re

RULE = re.compile(r"^(\w+)\(([^)]*)\)\s*:-\s*(.*?)\.\s*(?:%.*)?$")
ATOM = re.compile(r"(\w+)\(([^)]*)\)")
FACT_IN_LINE = re.compile(r"(\w+)\(([^)]*)\)\.")


def args(text):
    return tuple(a.strip() for a in text.split(",")) if text.strip() else ()


def is_var(t):
    return t[:1].isupper() or t[:1] == "_"


def rules_of(path):
    out = []
    for line in open(path).read().splitlines():
        m = RULE.match(line.strip())
        if m:
            out.append(((m.group(1), args(m.group(2))), [(p, args(a)) for p, a in ATOM.findall(m.group(3))]))
    return out


def facts_of(path):
    out = collections.defaultdict(set)
    for line in open(path).read().splitlines():
        line = line.split("%", 1)[0]
        if ":-" in line or re.match(r"^\s*(catalog|type|types|bwd|include|layers|stages)\b", line):
            continue
        for pred, a in FACT_IN_LINE.findall(line):
            out[pred].add(args(a))
    return out


class Model:
    def __init__(self, rules, facts):
        self.rules = rules
        self.db = collections.defaultdict(set)
        self.idx = {}  # (pred, positions) → {key: [row]}
        for p, rows in facts.items():
            self.db[p] |= rows
        self.solve()

    def index(self, pred, pos):
        k = (pred, pos)
        if k not in self.idx:
            d = collections.defaultdict(list)
            for row in self.db[pred]:
                d[tuple(row[i] for i in pos)].append(row)
            self.idx[k] = d
        return self.idx[k]

    def add(self, pred, rows):
        self.db[pred] |= rows
        for (p, pos), d in self.idx.items():
            if p == pred:
                for row in rows:
                    d[tuple(row[i] for i in pos)].append(row)

    def match(self, body, subst, rows_first):
        """Bindings of a conjunction: body[0] from rows_first, the rest from the model, most bound first."""
        def unify(atom_args, row, s):
            s = dict(s)
            for a, v in zip(atom_args, row):
                if is_var(a):
                    if s.setdefault(a, v) != v:
                        return None
                elif a != v:
                    return None
            return s

        def go(rest, s):
            if not rest:
                yield s
                return
            best = max(range(len(rest)), key=lambda i: sum(1 for a in rest[i][1] if not is_var(a) or a in s))
            pred, aa = rest[best]
            others = rest[:best] + rest[best + 1:]
            pos = tuple(i for i, a in enumerate(aa) if not is_var(a) or a in s)
            if pos:
                rows = self.index(pred, pos).get(tuple(s.get(aa[i], aa[i]) for i in pos), ())
            else:
                rows = self.db[pred]
            for row in list(rows):
                t = unify(aa, row, s)
                if t is not None:
                    yield from go(others, t)

        first_pred, first_args = body[0]
        for row in rows_first:
            s = unify(first_args, row, subst)
            if s is not None:
                yield from go(body[1:], s)

    def solve(self):
        delta = {p: set(rows) for p, rows in self.db.items()}
        first = True
        while True:
            new = collections.defaultdict(set)
            for (hp, ha), body in self.rules:
                for i, (bp, _) in enumerate(body):
                    if not first and not delta.get(bp):
                        continue
                    rows = self.db[bp] if first else delta[bp]
                    order = [body[i]] + body[:i] + body[i + 1:]
                    for s in self.match(order, {}, rows):
                        row = tuple(s.get(a, a) for a in ha)
                        if row not in self.db[hp]:
                            new[hp].add(row)
                    if first:
                        break  # the first round: every rule once, over the whole model
            if not new:
                return
            for p, rows in new.items():
                self.add(p, rows)
            delta, first = new, False

    def rows(self, pred):
        return self.db.get(pred, set())


def load(root, members):  # the modules in the directories named, with the logic member
    rules = rules_of(os.path.join(root, "logic", "logic.llp"))
    facts = collections.defaultdict(set)
    for m in list(members):
        for p, rows in facts_of(os.path.join(root, m, "facts.llp")).items():
            facts[p] |= rows
    return Model(rules, facts)
