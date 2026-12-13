# ontology3: what the merge wrote, and what it left out

Written by `tools/merge.py`.

| module | classes | properties | values | datatypes | statements |
|---|---:|---:|---:|---:|---:|
| `health` | 104 | 151 | 120 | 0 | 998 |
| `food` | 21 | 31 | 11 | 0 | 181 |
| `travel` | 38 | 106 | 0 | 0 | 450 |
| `commerce` | 152 | 199 | 0 | 0 | 1074 |
| `privacy` | 846 | 120 | 0 | 0 | 2058 |
| `rights` | 30 | 38 | 40 | 0 | 324 |
| `communication` | 44 | 53 | 13 | 0 | 293 |
| `quantities` | 1349 | 145 | 3213 | 0 | 45874 |
| `sensing` | 114 | 46 | 1 | 0 | 665 |
| `devices` | 1203 | 150 | 555 | 0 | 16507 |
| `places` | 276 | 131 | 0 | 0 | 1073 |
| `time` | 20 | 65 | 15 | 0 | 397 |
| `agents` | 123 | 247 | 5 | 0 | 1198 |
| `actions` | 282 | 124 | 0 | 0 | 1196 |
| `records` | 208 | 446 | 53 | 0 | 2276 |
| `core` | 152 | 472 | 430 | 34 | 3844 |
| all | 4962 | 2524 | 4456 | 34 | 78408 |

Statements of ontology2 that did not become statements here, by why:

| why | statements |
|---|---:|
| names a term that is left out | 6362 |
| says only which publication or scheme a term is in | 1135 |
| a statement about a property or a datatype itself (PP) | 163 |
| a statement about a property or a datatype itself (VP) | 52 |
| a statement about a property or a datatype itself (PC) | 45 |
| a statement about a property or a datatype itself (CP) | 14 |
| says a term of itself, once two names are one | 8 |
| domain_includes of PD: not a statement the united vocabulary has | 4 |
| domain_includes of PP: not a statement the united vocabulary has | 2 |
| left out by decision (names.yaml, unsay) | 1 |

A property united from several is whatever any of them was, so its domain and range are the union of theirs. Where the united properties stated them differently:

- domain, stated by each, differently: alternatives (…_union): 2: `had_role`, `part_of`
- domain, stated by only some: kept as what it is meant for (…_includes): 50: `at_time`, `controls`, `download_url`, `end_time`, `family_name`, `first`, `gender_text`, `has_agent`, `has_audience`, `has_catalog`, `has_dataset`, `has_day_of_week`, `has_distribution`, `has_duration_value`, `has_height`, `has_image`, `has_input`, `has_member`, `has_object`, `has_output`, `has_permission`, `has_prohibition`, `has_property`, `has_result`, `has_role`, `has_service`, `has_source`, `has_tag`, `has_unit`, `has_url`, `has_width`, `identifier`, `instrument`, `is_property_of`, `knows`, `last`, `latitude`, `location`, `longitude`, `member_of`, `name`, `observes`, `prev`, `produces`, `source`, `specialization_of`, `start_time`, `target`, `thumbnail`, `value`
- range, stated by each, differently: alternatives (…_union): 2: `part_of`, `specialization_of`
- range, stated by only some: kept as what it is meant for (…_includes): 57: `additional_name`, `address_region`, `at_time`, `category`, `deprecated_in_version`, `end_time`, `family_name`, `first`, `given_name`, `has_address`, `has_agent`, `has_audience`, `has_catalog`, `has_dataset`, `has_day_of_week`, `has_distribution`, `has_duration_value`, `has_height`, `has_image`, `has_member`, `has_name`, `has_object`, `has_output`, `has_permission`, `has_prohibition`, `has_property`, `has_quantity_kind`, `has_result`, `has_role`, `has_service`, `has_tag`, `has_unit`, `has_url`, `has_width`, `honorific_prefix`, `honorific_suffix`, `image_url`, `instrument`, `is_property_of`, `knows`, `last`, `latitude`, `location`, `longitude`, `member_of`, `name`, `note_text`, `organization_name`, `postal_code`, `prev`, `produces`, `start_time`, `street_address`, `target`, `thumbnail`, `title`, `version`
