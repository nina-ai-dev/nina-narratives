#!/usr/bin/env python3
"""ontology2: each published vocabulary encoded as Metis facts, as it is stated, and nothing else.

    ontology2/tools/gen.py SOURCES_DIR        from the fetched files (tools/fetch.py) to ontology2/<name>/, terms.llp

Every statement of a vocabulary's file whose parts are all named (IRIs) becomes one fact of the relations the rdf
member declares (ontology2/rdf/rdf.llp); the class expressions OWL builds from blank nodes are encoded where a fact
can say them (a restriction on a subclass, a union in a domain), and every statement left out is counted by its
predicate in the member's REPORT.md. Literals (labels, comments, definitions, numbers) are no facts: the labels go to
names.tsv beside the atom and its IRI. Nothing here knows any other ontology of this repository.

Needs rdflib and PyYAML. Run it with python -I on files fetched from the web.
"""
import collections, hashlib, os, re, sys

import rdflib
import yaml
from rdflib import BNode, Literal, URIRef
from rdflib.collection import Collection
from rdflib.namespace import OWL, RDF, RDFS, SKOS

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = yaml.safe_load(open(os.path.join(HERE, "sources.yaml")))
SCHEMA_NS = ("https://schema.org/", "http://schema.org/")

# The namespaces of the languages themselves and of vocabularies the files name but ontology2 does not encode: their
# terms are atoms too (a range of xsd:string, a superclass owl:Thing), and the check lists them as dangling.
META = {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#", "xsd": "http://www.w3.org/2001/XMLSchema#",
    "dcterms": "http://purl.org/dc/terms/", "dce": "http://purl.org/dc/elements/1.1/",
    "sh": "http://www.w3.org/ns/shacl#", "qudt": "http://qudt.org/schema/qudt/",
    "qk": "http://qudt.org/vocab/quantitykind/", "unit": "http://qudt.org/vocab/unit/",
    "bacnet": "http://data.ashrae.org/bacnet/2020#", "rec": "https://w3id.org/rec#",
    "geo": "http://www.opengis.net/ont/geosparql#", "wgs": "http://www.w3.org/2003/01/geo/wgs84_pos#",
    "vann": "http://purl.org/vocab/vann/", "vs": "http://www.w3.org/2003/06/sw-vocab-status/ns#",
    "cc": "http://creativecommons.org/ns#", "dctype": "http://purl.org/dc/dcmitype/",
    "locn": "http://www.w3.org/ns/locn#", "adms": "http://www.w3.org/ns/adms#",
    "hctl": "https://www.w3.org/2019/wot/hypermedia#", "jsonschema": "https://www.w3.org/2019/wot/json-schema#",
    "wotsec": "https://www.w3.org/2019/wot/security#", "tm": "https://www.w3.org/2019/wot/tm#",
    "pending": "https://pending.schema.org/", "ref": "https://brickschema.org/schema/Brick/ref#",
    "tag": "https://brickschema.org/schema/BrickTag#",
}

# Statements about a term's documentation, not about what it is: left out, and counted.
DOCUMENTATION = {RDFS.isDefinedBy, RDFS.seeAlso, OWL.versionInfo, OWL.imports, OWL.versionIRI, OWL.priorVersion,
                 OWL.backwardCompatibleWith, OWL.incompatibleWith}
DOC_NS = ("http://purl.org/dc/terms/", "http://purl.org/dc/elements/1.1/", "http://purl.org/vocab/vann/",
          "http://creativecommons.org/ns#", "http://www.w3.org/2003/06/sw-vocab-status/ns#", "http://xmlns.com/foaf/0.1/maker")

CLASS_TYPES = {OWL.Class, RDFS.Class}
PROPERTY_SORTS = {OWL.ObjectProperty: "object_property", OWL.DatatypeProperty: "datatype_property",
                  OWL.AnnotationProperty: "annotation_property", RDF.Property: None, OWL.OntologyProperty: None}
CHARACTERISTICS = {OWL.FunctionalProperty: "functional", OWL.InverseFunctionalProperty: "inverse_functional",
                   OWL.TransitiveProperty: "transitive", OWL.SymmetricProperty: "symmetric",
                   OWL.AsymmetricProperty: "asymmetric", OWL.ReflexiveProperty: "reflexive",
                   OWL.IrreflexiveProperty: "irreflexive"}
META_TYPES = CLASS_TYPES | set(PROPERTY_SORTS) | set(CHARACTERISTICS) | {
    RDFS.Datatype, OWL.Ontology, OWL.NamedIndividual, OWL.Restriction, OWL.AllDisjointClasses,
    OWL.AllDifferent, OWL.DeprecatedClass, OWL.DeprecatedProperty, RDF.List, OWL.AllDisjointProperties}


def load(path):
    data = open(path, "rb").read()
    g = rdflib.Graph()
    g.parse(data=data, format="xml" if data.lstrip().startswith(b"<") else "turtle")
    return g, hashlib.sha256(data).hexdigest()


def snake(local):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", local)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    return re.sub(r"_+", "_", s) or "x"


class Names:
    """IRI → atom: the vocabulary's prefix and its local name in snake case. Two IRIs on one atom: the class keeps it,
    the others take what they are (_prop, _val) and then a number; names.tsv says which is which."""

    def __init__(self):
        self.prefix = {}
        for name, s in SOURCES.items():
            for ns in s["ns"]:
                self.prefix[ns] = name
        for p, ns in META.items():
            self.prefix.setdefault(ns, p)
        self.iris = {}  # iri → kind

    def split(self, iri):
        if iri in self.prefix:  # a namespace named as a thing itself (oa: as an object)
            return self.prefix[iri], "namespace"
        best = ""
        for ns in self.prefix:
            if iri.startswith(ns) and len(ns) > len(best):
                best = ns
        if best and iri[len(best):]:
            return self.prefix[best], iri[len(best):]
        m = re.match(r"^(.*[#/])([^#/]+)$", iri)
        if not m:
            return "x" + hashlib.sha1(iri.encode()).hexdigest()[:6], "it"
        ns, local = m.groups()
        host = re.sub(r"^https?://(www\.)?", "", ns)
        return "x_" + snake(host)[:24] + "_" + hashlib.sha1(ns.encode()).hexdigest()[:4], local

    def see(self, iri, kind):
        if kind == "class" or iri not in self.iris:
            self.iris[iri] = kind

    def assign(self):
        by = collections.defaultdict(list)
        for iri, kind in self.iris.items():
            p, local = self.split(iri)
            by[p + "_" + snake(local)].append((iri, kind))
        self.atom = {}
        rank = {"class": 0, "property": 1, "datatype": 2, "individual": 3, "term": 4}
        for base, xs in by.items():
            xs.sort(key=lambda x: (rank[x[1]], x[0]))
            taken = set()
            for i, (iri, kind) in enumerate(xs):
                a = base if i == 0 else base + {"property": "_prop", "individual": "_val"}.get(kind, "_term")
                n = 2
                while a in taken:
                    a, n = f"{base}_{n}", n + 1
                taken.add(a)
                self.atom[iri] = a
        return self.atom


def items(g, node):
    try:
        return list(Collection(g, node))
    except Exception:
        return []


class Member:
    def __init__(self, name, g, names):
        self.name, self.g, self.names = name, g, names
        self.facts = set()          # (relation, (iri | bound, …))
        self.left = collections.Counter()  # what was left out, by why and predicate
        self.bounds = set()
        self.labels = {}

    def fact(self, rel, *args):
        for a in args:
            if isinstance(a, URIRef):
                self.names.see(str(a), "term")
        self.facts.add((rel, tuple(str(a) if isinstance(a, URIRef) else a for a in args)))

    def restriction(self, c, r, how):
        """c under (or equal to) the restriction r: some, only, a value, a cardinality."""
        g = self.g
        p = g.value(r, OWL.onProperty)
        if not isinstance(p, URIRef):
            self.left[how + " restriction on an unnamed property"] += 1
            return
        for pred, rel in ((OWL.someValuesFrom, "some"), (OWL.allValuesFrom, "only")):
            v = g.value(r, pred)
            if isinstance(v, URIRef):
                self.fact(rel if how == "sub" else "iff_" + rel, c, p, v)
                return
            if v is not None:
                self.left[f"{how} {rel} of an unnamed class expression"] += 1
                return
        v = g.value(r, OWL.hasValue)
        if isinstance(v, URIRef):
            self.fact("has_value" if how == "sub" else "iff_has_value", c, p, v)
            return
        if v is not None:
            self.left[f"{how} hasValue of a literal"] += 1
            return
        for pred, word in ((OWL.cardinality, "exactly"), (OWL.qualifiedCardinality, "exactly"),
                           (OWL.minCardinality, "min"), (OWL.minQualifiedCardinality, "min"),
                           (OWL.maxCardinality, "max"), (OWL.maxQualifiedCardinality, "max")):
            v = g.value(r, pred)
            if v is not None:
                bound = f"{word}_{int(v)}"
                self.bounds.add(bound)
                q = g.value(r, OWL.onClass) or g.value(r, OWL.onDataRange)
                rel = "card" if q is None else "qcard"
                rel = rel if how == "sub" else "iff_" + rel
                if q is None:
                    self.fact(rel, c, p, bound)
                elif isinstance(q, URIRef):
                    self.fact(rel, c, p, bound, q)
                else:
                    self.left[f"{how} qualified cardinality on an unnamed class"] += 1
                return
        self.left[how + " restriction of another kind"] += 1

    def build(self):
        g = self.g
        own = tuple(SOURCES[self.name]["ns"])
        # what each named subject is
        for s, t in g.subject_objects(RDF.type):
            if not isinstance(s, URIRef):
                continue
            if t in CLASS_TYPES:
                self.names.see(str(s), "class")
                self.fact("class", s)
            elif t in PROPERTY_SORTS:
                self.names.see(str(s), "property")
                self.fact("property", s)
                if PROPERTY_SORTS[t]:
                    self.fact(PROPERTY_SORTS[t], s)
            elif t in CHARACTERISTICS:
                self.names.see(str(s), "property")
                self.fact("property", s)
                self.fact(CHARACTERISTICS[t], s)
            elif t == RDFS.Datatype:
                self.names.see(str(s), "datatype")
                self.fact("datatype", s)
            elif t in (OWL.DeprecatedClass, OWL.DeprecatedProperty):
                self.fact("deprecated", s)
            elif t in (OWL.Ontology, OWL.NamedIndividual):
                continue
            elif isinstance(t, URIRef):
                self.names.see(str(s), "individual")
                self.fact("member", t, s)
        for s, p, o in g:
            if isinstance(o, Literal):
                if p in (RDFS.label, SKOS.prefLabel) and isinstance(s, URIRef) and (o.language in (None, "en")):
                    self.labels.setdefault(str(s), str(o))
                elif p == OWL.deprecated and isinstance(s, URIRef) and str(o).lower() == "true":
                    self.fact("deprecated", s)
                else:
                    self.left["a literal: " + self.short(p)] += 1
                continue
            if p == RDF.type:
                if not isinstance(s, URIRef) and o not in META_TYPES:
                    self.left["an unnamed individual"] += 1
                continue
            if not isinstance(s, URIRef):
                if not (p in (RDF.first, RDF.rest) or g.value(s, RDF.type) in (OWL.Restriction, OWL.AllDisjointClasses)
                        or p in (OWL.unionOf, OWL.intersectionOf, OWL.oneOf, OWL.members, OWL.complementOf,
                                 OWL.onProperty, OWL.someValuesFrom, OWL.allValuesFrom, OWL.hasValue, OWL.onClass,
                                 OWL.onDataRange, OWL.cardinality, OWL.minCardinality, OWL.maxCardinality,
                                 OWL.qualifiedCardinality, OWL.minQualifiedCardinality, OWL.maxQualifiedCardinality,
                                 OWL.withRestrictions, OWL.onDatatype, OWL.distinctMembers, OWL.inverseOf,
                                 OWL.propertyChainAxiom)):
                    self.left["said of an unnamed node: " + self.short(p)] += 1
                continue
            if p in DOCUMENTATION or str(p).startswith(DOC_NS):
                self.left["documentation: " + self.short(p)] += 1
                continue
            if p == RDFS.subClassOf:
                self.sub(s, o, "sub")
            elif p == OWL.equivalentClass:
                if isinstance(o, URIRef):
                    self.fact("equivalent_class", s, o)
                else:
                    self.sub(s, o, "iff")
            elif p == OWL.disjointWith:
                if isinstance(o, URIRef):
                    self.fact("disjoint", s, o)
                else:
                    self.left["disjoint with an unnamed class"] += 1
            elif p == OWL.disjointUnionOf:
                ms = items(g, o)
                for a in ms:
                    if isinstance(a, URIRef):
                        self.fact("union_of", s, a)
                        self.fact("sub_class", a, s)
                for i, a in enumerate(ms):
                    for b in ms[i + 1:]:
                        if isinstance(a, URIRef) and isinstance(b, URIRef):
                            self.fact("disjoint", a, b)
            elif p == OWL.unionOf:
                for a in items(g, o):
                    if isinstance(a, URIRef):
                        self.fact("union_of", s, a)
                    else:
                        self.left["union of an unnamed class"] += 1
            elif p == OWL.oneOf:
                for a in items(g, o):
                    if isinstance(a, URIRef):
                        self.fact("one_of", s, a)
                    else:
                        self.left["one of a literal"] += 1
            elif p == RDFS.subPropertyOf:
                self.named2("sub_property", s, o)
            elif p == OWL.equivalentProperty:
                self.named2("equivalent_property", s, o)
            elif p == OWL.inverseOf:
                self.named2("inverse", s, o)
            elif p == OWL.propertyDisjointWith:
                self.named2("property_disjoint", s, o)
            elif p in (RDFS.domain, RDFS.range):
                rel = "domain" if p == RDFS.domain else "range"
                if isinstance(o, URIRef):
                    self.fact(rel, s, o)
                else:
                    us = items(g, g.value(o, OWL.unionOf))
                    if us and all(isinstance(u, URIRef) for u in us):
                        for u in us:
                            self.fact(rel + "_union", s, u)
                    else:
                        self.left[f"{rel} an unnamed class expression"] += 1
            elif str(p) in (ns + "domainIncludes" for ns in SCHEMA_NS) or str(p) in (ns + "rangeIncludes" for ns in SCHEMA_NS):
                self.named2("domain_includes" if str(p).endswith("domainIncludes") else "range_includes", s, o)
            elif p == OWL.propertyChainAxiom:
                self.left["a property chain"] += 1
            elif isinstance(o, URIRef):
                self.fact("holds", p, s, o)
            else:
                self.left["an unnamed value: " + self.short(p)] += 1
        for d in g.subjects(RDF.type, OWL.AllDisjointClasses):
            ms = [m for m in items(g, g.value(d, OWL.members)) if isinstance(m, URIRef)]
            for i, a in enumerate(ms):
                for b in ms[i + 1:]:
                    self.fact("disjoint", a, b)
        self.own = own

    def sub(self, s, o, how):
        if isinstance(o, URIRef):
            self.fact("sub_class" if how == "sub" else "equivalent_class", s, o)
            return
        g = self.g
        if g.value(o, RDF.type) == OWL.Restriction:
            self.restriction(s, o, how)
            return
        inter = g.value(o, OWL.intersectionOf)
        if inter is not None:  # under (or equal to) all of them
            for a in items(g, inter):
                if isinstance(a, URIRef):
                    self.fact("sub_class" if how == "sub" else "iff_all", s, a)
                elif g.value(a, RDF.type) == OWL.Restriction:
                    self.restriction(s, a, how)
                else:
                    self.left[f"{how}: an unnamed class in an intersection"] += 1
            return
        union = g.value(o, OWL.unionOf)
        if union is not None:
            us = items(g, union)
            if all(isinstance(u, URIRef) for u in us):
                for u in us:
                    self.fact("sub_union" if how == "sub" else "union_of", s, u)
                return
        comp = g.value(o, OWL.complementOf)
        if isinstance(comp, URIRef) and how == "sub":
            self.fact("disjoint", s, comp)
            return
        self.left[f"{how}: another class expression"] += 1

    def named2(self, rel, s, o):
        if isinstance(o, URIRef):
            self.fact(rel, s, o)
        else:
            self.left[rel + " an unnamed node"] += 1

    def short(self, p):
        pre, local = self.names.split(str(p))
        return pre + ":" + local


def main(src):
    names = Names()
    members = {}
    meta = {}
    for name, s in SOURCES.items():
        g, sha = load(os.path.join(src, name + ".raw"))
        if sha != s["sha256"]:
            sys.exit(f"{name}: the file is not the one sources.yaml names (sha256 {sha})")
        m = Member(name, g, names)
        m.build()
        members[name] = m
        meta[name] = {o for o in g.subjects(RDF.type, OWL.Ontology)}
    atom = names.assign()
    bounds = sorted(set().union(*(m.bounds for m in members.values())), key=lambda b: (b.split("_")[0], int(b.split("_")[1])))
    owners = {}
    for name, m in members.items():
        for iri in names.iris:
            if iri.startswith(m.own):
                owners.setdefault(iri, name)
    out = os.path.join(HERE)
    terms = sorted(set(atom.values()))
    with open(os.path.join(out, "terms.llp"), "w") as f:
        f.write("% ontology2/terms.llp: GENERATED by tools/gen.py from sources.yaml. Every term any vocabulary's file names,\n"
                "% as one atom (names.tsv in each member says which IRI). Do not edit.\n"
                "catalog o2_terms 1.\n")
        f.write("type term {" + "\n  ".join(" ".join(terms[i:i + 8]) for i in range(0, len(terms), 8)) + "}.\n")
        f.write("type bound {" + " ".join(bounds) + "}.\n")
    order = list(SOURCES)
    for name, m in members.items():
        d = os.path.join(out, name)
        os.makedirs(os.path.join(d, "sim"), exist_ok=True)
        s = SOURCES[name]
        needs = ["rdf"]
        refs = collections.Counter()
        for rel, args in m.facts:
            for a in args:
                o = owners.get(a)
                if o and o != name:
                    refs[o] += 1
        header = (f"% ontology2/{name}: {s['title']}, as its published file states it, and nothing else.\n"
                  f"% source: {s['url']} (sha256 {s['sha256'][:16]}…, fetched 2026-12-13); licence: {s['licence']}.\n"
                  f"% GENERATED by ontology2/tools/gen.py: do not edit; what was left out is in REPORT.md.\n")
        with open(os.path.join(d, name + ".llp"), "w") as f:
            f.write(header + f"% It names terms of: {', '.join(sorted(refs)) or 'no other encoded vocabulary'} (one type of\n"
                    "% terms for all: those are atoms here, and their own statements are in their members).\n"
                    f"% needs: {' '.join(needs)}\ncatalog o2_{name} 1.\n")
        rels = collections.Counter(rel for rel, _ in m.facts)
        with open(os.path.join(d, "facts.llp"), "w") as f:
            f.write(header + f"catalog o2_{name}_facts 1.\n")
            for rel in sorted(rels):
                f.write(f"% {rel}\n")
                for r, args in sorted(x for x in m.facts if x[0] == rel):
                    f.write(f"{r}({', '.join(atom.get(a, a) for a in args)}).\n")
        with open(os.path.join(d, "names.tsv"), "w") as f:
            f.write("atom\tiri\tkind\tlabel\n")
            seen = {a for _, args in m.facts for a in args if a in atom}
            for iri in sorted(seen, key=lambda i: atom[i]):
                f.write(f"{atom[iri]}\t{iri}\t{names.iris[iri]}\t{m.labels.get(iri, '')}\n")
        with open(os.path.join(d, "sim", "world.llp"), "w") as f:
            f.write(f"% ontology2/{name} alone, with the rdf member and every term. Load it with metisc or metispy.\n"
                    f"catalog o2_{name}_sim 1.\nlayers (dyn).\nstages (act).\n"
                    f'include "../../terms.llp".\ninclude "../../rdf/rdf.llp".\ninclude "../../rdf/facts.llp".\n'
                    f'include "../{name}.llp".\ninclude "../facts.llp".\n')
        with open(os.path.join(d, "REPORT.md"), "w") as f:
            f.write(f"# ontology2/{name}: what was encoded and what was left out\n\n"
                    f"{s['title']}, {s['url']}, sha256 `{s['sha256']}`.\n\n"
                    f"{len(m.facts)} facts; {len(seen)} terms named; {sum(m.left.values())} statements left out.\n\n"
                    "| relation | facts |\n|---|---|\n" + "".join(f"| {r} | {n} |\n" for r, n in sorted(rels.items())) +
                    "\n| left out | statements |\n|---|---|\n" +
                    "".join(f"| {k} | {n} |\n" for k, n in m.left.most_common()) +
                    ("\nTerms of other encoded vocabularies it names: " + ", ".join(f"{k} ({n})" for k, n in sorted(refs.items())) + ".\n" if refs else ""))
        print(f"{name:7} {len(m.facts):6} facts  {sum(m.left.values()):6} left out")
    print(f"{len(terms)} terms, bounds {bounds}")


if __name__ == "__main__":
    main(sys.argv[1])
