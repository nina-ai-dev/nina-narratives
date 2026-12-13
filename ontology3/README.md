# ontology3: one vocabulary, in modules by domain (experimental, step 1 of 4)

The maintainer, 2026-12-13: rewrite ontology2 into a united vocabulary, without bridges and without provenance
("we will never keep them backward compatible and consistent"), split into modules by domain, and verify
contradictions on the new tree and its relations.

ontology2 holds 18 published vocabularies as they are, one member each, every term under its vocabulary's prefix.
ontology3 is built from it and from nothing else: a term is a plain name (`person`, `sensor`, `room`), declared in
one module, with every statement any vocabulary made about it; one tree of classes under one top; no contradiction
allowed. No image includes it, and no rule of hers reads it.

## Where it stands

Step 1: the decisions that shape everything else, for review before anything is merged.

| file | what it decides |
|---|---|
| `plan/names.yaml` | one name, one meaning: which same-named terms are split, which differently named ones are one, which are left out |
| `plan/upper.yaml` | the top of the tree: the upper classes, a parent for each class that had none, what is disjoint |
| `plan/modules.yaml` | the modules, and the classes each starts from |
| `plan/REPORT.md` | what these give when applied to ontology2 (written by the tool) |

    python -I ontology3/tools/plan.py --write          # PyYAML; rewrites plan/REPORT.md, fails on a decision that does not fit
    python -I ontology3/tools/plan.py --list roots     # also: kids CLASS…, overlap A B, torn, spread, module NAME

The keys in `names.yaml` are ontology2's atoms: they say exactly which term a decision is about. They, the tool and
`plan/` are the bootstrap's: when the result is accepted they are deleted, and ontology3 is plain text kept by hand,
with no trace of where a term came from.

## What step 1 checks, and what it does not

It checks the class tree: every class reaches `thing`, no class is in a circle, no class stands under two upper
classes that are stated disjoint, every term has one module. It does not yet check the properties (a property whose
domain and range contradict the tree), the values, or the vocabularies' own axioms (BOT's and FOAF's disjointness,
functional and asymmetric properties): that is step 3, on the merged facts, with the rules of `ontology2/rdf`.

## Next

2. the merge itself: the modules as `<module>/<module>.llp`, `facts.llp`, `sim/world.llp`;
3. contradiction rounds until the check finds none;
4. the final check and this README rewritten.
