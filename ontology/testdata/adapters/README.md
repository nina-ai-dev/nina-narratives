# Two adapters said as ports: the port rows for what an `ontology.yaml` says

`ontology/test_ports.py` tests her port vocabulary's adapter rows (`ontology/port/port.llp`: `by`, `reads`, `hosted`,
`reads_as`, `signs`, `provides`; s-bc9a6dee O3) on two unrelated plugins:

- **tuya**, the example of `ontology/providers.py`: two kinds of device of its own, each under one class of hers by its
  `is_a` (a fan is `airing`, a lamp is `lighting`: a class her ontology has, never a nearest one); one tool for several verbs, told apart by the value of
  its `action` argument; a sign of an occurrence (a fan's speed: `airing`); her `home` skill for lighting.
- **kitchen**, the kitchen package's readings: tools her host calls and never a task (named in its `host.yaml`), a read
  of a class of hers (recipes), a value reading (the kitchen's temperature), a true reading (someone at the hob), and
  her `provisioning` skill for recipes.

Two more for `reaches` (the parts of a contact a deed reaches): **mail**, a mail provider's draft (tell a person,
told apart by its `action`, at a contact's mail only), and **chat**, a chat provider's send (at a contact's WhatsApp
only), as her own `app/ontology.yaml` says them.

None is a plugin of hers: they are fixtures, and their `port.rows` are written by `ontology/ports.py --write`.
