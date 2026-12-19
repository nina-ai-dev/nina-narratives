# Cabin management field

[Field and relationships](cabin.yaml) · [Nina’s ontology](../README.md) · [World contracts](../../interfaces/README.md)

**Research branch.** This field gives Nina a vocabulary for reasoning about a person in a shared space. The plugin maps equipment, interprets a settled cabin snapshot and suggests a remedy. Nina owns the meaning of evidence, consent and authority. The service owns the resource. Nothing here registers an actuator, changes her running class tree or gives a plugin permission to act.

## What the world knows

| Question | Link in the field | Inference limit |
| --- | --- | --- |
| What exists? | A vehicle contains a cabin with zones. A physical seat is an asset in one zone. A device may serve several zones. | A service can affect more people than the one who spoke. The existing [travel seat](../domains/travel/facts.llp) is intangible. |
| Who is present? | A seat observation supports a time-limited assignment to a visit. A separate identification may connect that visit to a person. | An occupied seat is sufficient for anonymous presence. It identifies nobody. A belt signal proves neither occupancy nor identity. |
| What does somebody want? | A preference has a person, provenance, scope and permission for use. A visit can have a temporary requirement or request. | An observed activity or inferred preference never writes a profile. Preserve a stated wish over a guess. Retain the requested accommodation without a diagnosis. |
| How do they feel? | A condition relates a visit, zone, dimension, evidence and time limit. Confidence belongs to the assertion. | Ambient temperature belongs to the cabin. It cannot say how a passenger feels. Preserve missing confidence as unknown. |
| What is happening? | A situation binds evidence to one revision of a journey, with its participants, activities and motion. | Loss of a signal cannot establish a stationary vehicle. One sample cannot establish a journey. |
| What could help? | A proposal has a beneficiary, affected visits and a discovered capability. A result can have an independent confirming observation. | A target or an accepted command cannot establish an effect. |

For a thermal example, 24 °C is a measured cabin condition. “I feel cold” is a report. A hypothesis about a draught is an inference. “I want 22 °C” states a desire. A proposed 22 °C station setting is a target. All five can coexist. Only another observation can establish the subsequent state. The same separation applies to acoustic, visual, physical, atmospheric, social and activity-related comfort.

## Permission model under review

1. Keep each world scoped to its vehicle and journey. Resolve readings to a feature of interest before applying a quality. The existing [home thermometer carrier](../provides.yaml) is specific to the home. A vehicle reading must stay isolated.
2. Scope personal evidence to an assignment episode. A seat change ends that association. A new guest starts anonymous. Withdraw access to the prior profile on loss of evidence or permission. No identity is required to request an accommodation.
3. Compute the affected group from service coverage and current occupancy. For shared audio, a private listener’s preference alone cannot speak for the cabin. A missing participant or missing decision leaves the scope unresolved. A refusal makes it contested. Agreement requires affirmative evidence for the entire current group. A change to the group, request or resource invalidates it.
4. Agreement can support a **proposal**. Any future act requires judgement of the specific deed, actor and context under [Nina’s trust model](../SECURITY.md). That model documents limits on live speaker identification and authority. A voice turn alone cannot bind a profile or establish the affected group. A proposal supplies no execution token. A future service would independently recheck scope, freshness and authority. Manual intervention supersedes a pending proposal.
5. The research ceiling for comfort is a proposal. Convenience features such as moving seats and windows are descriptive only. Driving and safety controls have no operation in this field. Profile retention, raw passenger history and permanent learned preferences are outside this study.

The [tests](../test_cabin.py) check declared relationships and the ceiling of the model. Runtime enforcement requires a trusted producer of scope and consent, freshness rules, and a verified host binding. No such integration is assumed.

## Sources and choices

- [E-Cabin, §§3.2–3.4](https://www.mdpi.com/1424-8220/19/5/1060) separates passenger characteristics, equipment and comfort reasoning. Reuse those distinctions and activities. Leave the cruise-ship control assumptions behind.
- [Feld and Müller, The Automotive Ontology](https://www.dfki.de/fileadmin/user_upload/import/5695_FeldEtAl11a.pdf) connects vehicle interior, users and trips. Add an expiring visit between the physical seat and a profile.
- [COVESA VSS](https://covesa.github.io/vehicle_signal_specification/) supplies signal names and types at the provider boundary. [Seating capabilities](https://covesa.atlassian.net/wiki/spaces/WIK4/pages/39059848/Capabilities+Project+-+Seating+Capabilities) are a discovery reference. A catalog entry alone cannot establish installed hardware or grant control.
- [SAREF4AUTO 1.1.1](https://saref.etsi.org/saref4auto/v1.1.1/) and [SOSA/SSN](https://www.w3.org/TR/vocab-ssn/) inform the links among a device, observation, property, subject and result. This field uses Nina’s existing classes without importing an OWL runtime.
- [Klotz et al., driving context and VSSo](https://www.eurecom.fr/publication/5848) distinguish events from continuing state. A seat change ends a binding. A current assignment persists only while its supporting evidence remains valid.
