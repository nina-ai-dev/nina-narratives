# ontology2: the published vocabularies, encoded as they are (experimental)

The maintainer, 2026-12-13: ontologies are written before plugins; they are the base for abstract reasoning, and
dangling branches do not matter. The first ontology (`ontology/`) was built over what her plugins already did, and it
is small next to what the standard vocabularies say. ontology2 starts again, on a clean slate: it encodes the
vocabularies the first one aligns to (`ontology/meaning/align.yaml`), and six more W3C ones a home companion needs,
**honestly and alone**. It names nothing of `ontology/`, and nothing in it was chosen to fit her present
implementation. It is experimental: no image includes it, and no rule of hers reads it.

## What is in it

| member | vocabulary | facts |
|---|---|---:|
| `sosa`, `ssn` | W3C/OGC Semantic Sensor Network (SOSA core, SSN) | 180, 149 |
| `prov` | W3C PROV-O | 458 |
| `time` | W3C/OGC OWL-Time | 373 |
| `skos` | W3C SKOS Core | 116 |
| `org` | W3C Organization Ontology | 198 |
| `vcard` | W3C vCard Ontology | 368 |
| `odrl` | W3C ODRL 2.2 | 1,036 |
| `dcat` | W3C DCAT 3 | 182 |
| `as` | W3C Activity Streams 2.0 | 479 |
| `oa` | W3C Web Annotation | 118 |
| `td` | W3C WoT Thing Description | 151 |
| `dpv` | W3C DPV 2.3 (Community Group) | 5,957 |
| `bot` | W3C LBD Building Topology Ontology | 167 |
| `foaf` | FOAF | 321 |
| `schema` | schema.org (current, with pending) | 11,467 |
| `saref` | ETSI SAREF Core 4.1.1 | 504 |
| `brick` | Brick 1.5.0 | 23,130 |
| `qudt`, `qk`, `unit`, `qkdv`, `prefix`, `sou` | QUDT 3.5.4: its schema, quantity kinds, units, dimension vectors, prefixes, systems of units (added for ontology3) | 942, 18,040, 23,787, 1,221, 104, 69 |

89,517 facts over 15,501 terms. `sources.yaml` names each file: its address, its sha256 and its licence. The files
themselves are not kept here: their licences differ, and the hash says exactly which file was read.
Wikidata, which `align.yaml` also uses, is a knowledge base, not an ontology file: it is not here.

## The format

The same as `ontology/`: each member is `<name>/<name>.llp` (its header, `% needs:`), `<name>/facts.llp` (its
knowledge) and `<name>/sim/world.llp` (it alone, to load). Three things are new:

- **`rdf/`** is the one member written by hand: the relations every statement goes into, and what RDF Schema and
  OWL 2 say follows from them (`above`, `prop_above`, `entails`, `instance`: rdfs2, 3, 5, 7, 9, 11 and OWL 2 RL's
  equivalence, inverse, symmetric and transitive properties, intersections and unions of named classes), and the
  flaws: where the statements cannot all hold.
- **`terms.llp`** declares one type `term` for every member: a vocabulary names others' terms (SSN names SOSA's,
  DCAT names PROV's), and those are the same atoms.
- **`names.tsv`** in each member maps each atom back to its IRI, its kind and its English label. An atom is the
  vocabulary's prefix and the local name in snake case (`schema:InstantaneousEvent` is `schema_instantaneous_event`).
  Where two IRIs would get one atom, the class keeps it and the property takes `_prop`.

One relation for each kind of statement, named as the standards name them:

| relation | from |
|---|---|
| `class`, `property`, `datatype`, `object_property`, `datatype_property`, `annotation_property`, `functional`, `transitive`, `symmetric`, … | `rdf:type` with a type of the languages themselves |
| `member(C, I)` | `I rdf:type C` for any other class (ODRL's actions, schema.org's enumeration values, SKOS concepts) |
| `sub_class`, `equivalent_class`, `disjoint`, `union_of`, `sub_union`, `iff_all`, `one_of` | subclass and class axioms between named classes |
| `sub_property`, `equivalent_property`, `inverse`, `property_disjoint` | property axioms |
| `domain`, `range`, `domain_union`, `range_union` | `rdfs:domain`, `rdfs:range` (a named class, or a union of them) |
| `domain_includes`, `range_includes` | schema.org's soft `domainIncludes` / `rangeIncludes` (no entailment: as schema.org means them) |
| `some`, `only`, `has_value`, `card`, `qcard` (and `iff_…`) | OWL restrictions a class is under (or equal to) |
| `holds(P, S, O)` | any other statement of named terms: `skos:broader`, `odrl:includedIn`, `brick:hasAssociatedTag`, … |
| `deprecated` | `owl:deprecated true` |

## What was left out

Each member's `REPORT.md` counts every statement that did not become a fact, by why:

- literals (labels, comments, definitions, dates): LLP has no strings; the English labels are in `names.tsv`;
- documentation (`rdfs:isDefinedBy`, `rdfs:seeAlso`, Dublin Core annotations);
- class expressions no fact can say (a union inside an intersection, a property chain, a restriction on an unnamed
  class);
- Brick's SHACL rules (about 6,100: how Brick infers a point's class from its tags) and its shapes. A SHACL rule
  is no class statement; an `ontology2/shacl` member would be its own work;
- the vocabularies Brick imports and ontology2 does not encode (BACnet, REC): their terms are atoms, dangling.

## The check

    METISC=… METISPY=… ontology2/check.py

1. each member compiles alone with `rdf/`, and all together (metisc);
2. the rules read alike: on `fixture/` (invented terms, no circles), metispy's tabled SLD solver and the least model
   give every derived relation the same members, metisc's grounding of the flaws agrees, and every flaw fires;
3. the flaws of each member and of all together, and one bad row for each in a real vocabulary;
4. the odd but legal (a subclass circle, a pun) and the dangling;
5. size.

The findings are kept in `FINDINGS.golden`: a change of a vocabulary or of the rules that changes them fails the
check until a person reads them and runs `check.py --update`.

**Why a least model** (`model.py`): metisc grounds a rule by enumerating each variable over its type, and 15,501
terms make a three-place relation 7.8 × 10¹¹ candidates. metispy's top-down solver falls back to plain SLD where a
call meets itself, and real vocabularies are full of circles: every `owl:equivalentClass` is one. The least model of
the same rules (`model.py` reads `rdf/rdf.llp` as written and holds no rule of its own) is what the standards mean
there, and section 2 shows it agrees with both toolchains where they can answer.

## What it found (2026-12-13)

No statements that cannot all hold, in any vocabulary alone or all together. What it did find:

- **schema.org states `prov:atTime a rdfs:Class`**, and `schema:timestamp owl:equivalentClass prov:atTime`. PROV-O
  makes `prov:atTime` a datatype property; the pending `timestamp` is a property too. The pun (`pun(prov_at_time)`)
  shows only when the two are loaded together.
- **Brick's 106 aliases** are each stated as a subclass and an equivalent class of their name (`brick:AED` and
  `brick:Automated_External_Defibrillator`): circles, which OWL reads as one class.
- **Terms of a vocabulary's own namespace that it never declares** (dangling, of its own): Brick 34 (its own
  quantities, `brick:Active_Energy` and the rest, deprecated in 1.4.4 and 1.5.0 for QUDT's: the file states only that
  each is deprecated and what replaces it, never what it is), DCAT 6 (`dcat:next`, `dcat:inCatalog`, …: named only as
  the `owl:inverseOf` of a declared property, with no type of their own, which OWL 2 DL asks for), schema.org 18
  (pages under `schema.org/docs/`, named as contributors).
- Dangling into vocabularies not encoded: xsd datatypes, Dublin Core, GeoSPARQL, … (allowed: section 4 lists
  them by member).

## Regenerating

    ontology2/tools/fetch.py DIR      # fetch each file and check its sha256 (outside the repository)
    python -I ontology2/tools/gen.py DIR   # rdflib, PyYAML: the members, terms.llp, names.tsv, REPORT.md

`gen.py` refuses a file whose hash is not the one `sources.yaml` names.
