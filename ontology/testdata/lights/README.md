# The retired lights package, frozen: the joint check's worked example

`ontology/test_joint.py` and `ontology/test_bridges.py` test the checkers themselves (a wrong step is found, a bridge
with its verbs crossed is found) on one package they know by heart. That package was the lights (nina-ha-plugin
`domains/lights` at fdeb554), retired from her catalog by HOME-MODEL.md §10 step 7 (2026-12-12): the home's devices
(`devices/devices`) took its place. Its copy here, with the interface and the map it was written against
(nina-household-plugin at 8f50a65), keeps the checkers' tests as they were. Nothing deploys from here.
