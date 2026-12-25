# ontology3: the publications it was written from

ontology3 keeps no record of which term came from where: it is one vocabulary, renamed and rearranged. It was
written from the publications below, and their licences ask that they be named. Each remains its publisher's; none
of them endorses this work.

| publication | address | licence |
|---|---|---|
| Sensor, Observation, Sample, and Actuator (SOSA) | https://www.w3.org/ns/sosa/ | W3C Software and Document License 2015; OGC Software |
| Semantic Sensor Network (SSN) | https://www.w3.org/ns/ssn/ | W3C Software and Document License 2015; OGC Software |
| PROV-O (Recommendation 2013-04-30) | https://www.w3.org/ns/prov-o | W3C Document License |
| OWL-Time (2016 edition, modified 2017-04-06) | https://www.w3.org/2006/time | CC BY 4.0 |
| SKOS Core | http://www.w3.org/2004/02/skos/core.rdf | W3C Document License |
| The Organization Ontology 0.8 | https://www.w3.org/ns/org.ttl | ODC PDDL 1.0 |
| vCard Ontology | https://www.w3.org/2006/vcard/ns.ttl | W3C Document License |
| ODRL Vocabulary 2.2 | https://www.w3.org/ns/odrl/2/ODRL22.ttl | W3C Document License |
| Data Catalog Vocabulary (DCAT) 3 | https://www.w3.org/ns/dcat3.ttl | CC BY 4.0 |
| Activity Streams 2.0 | https://www.w3.org/ns/activitystreams-owl | W3C Document License |
| Web Annotation Ontology (2016-11-12) | https://www.w3.org/ns/oa.ttl | W3C Document License |
| WoT Thing Description Ontology 0.9.0 | https://www.w3.org/2019/wot/td | CC BY 4.0 |
| Data Privacy Vocabulary (DPV) 2.3 | https://w3id.org/dpv | W3C Document License 2023 |
| Building Topology Ontology (BOT) 0.3.2 | https://w3id.org/bot | CC BY 1.0 |
| Friend of a Friend (FOAF) 0.99 | http://xmlns.com/foaf/spec/index.rdf | CC BY 1.0 |
| schema.org (as of 2026-12-13) | https://schema.org/version/latest/schemaorg-current-https.ttl | CC BY-SA 3.0 |
| SAREF Core 4.1.1 (ETSI) | https://saref.etsi.org/core/ | ETSI Software License (BSD-3-Clause) |
| Brick 1.5.0, with the RealEstateCore terms it carries | https://brickschema.org/schema/Brick.ttl | BSD-3-Clause |
| QUDT 3.5.4: schema, quantity kinds, units, dimension vectors, prefixes, systems of units | https://qudt.org/ | CC BY 4.0 (attribution to QUDT.org; its unit tables include UCUM codes, © Regenstrief Institute and the UCUM Organization) |
| COVESA Vehicle Signal Specification (VSS) 6.0, as AGL builds it with its overlay: signal names, kinds, datatypes, units, bounds and allowed words, in `fields/vss.tsv` only (one file, under MPL-2.0 as a file; no description copied; made by `tools/vss_extract.py`) | https://github.com/COVESA/vehicle_signal_specification (release/6.0 at 20c609bf); AGL's `agl_vss_overlay.vspec`, meta-agl-demo at d7e72dd3 | MPL-2.0 |

Open question for the maintainer: this repository is under Apache-2.0, and schema.org's licence is share-alike
(CC BY-SA 3.0). Whether the modules that hold schema.org's terms may stay under Apache-2.0, or need a notice of
their own, is not settled here.

`fields/car.yaml` names signal paths of that catalogue, as code names an interface, and carries no text of it: it
stays under this repository's licence. That reading (ivx-controller, 2026-12-25) is ours and not a lawyer's; if a
later one says a table of names must carry MPL-2.0 too, it is that file's header that changes.

The encoding of each publication as it was published (ontology2), and the decisions and tools that wrote ontology3
from it, are in this repository's history up to commit 64c9524.
