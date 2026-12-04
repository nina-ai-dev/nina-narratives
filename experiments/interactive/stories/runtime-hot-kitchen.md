# A hot kitchen, in the runtime (EXPERIMENTAL; persona-kitchen, Live, the interact port; card worded by gpt-oss:20b)

The real composition runs in the SITL: the persona, the kitchen plugin, her ontology in the director. The director's
remedy choice (price_remedies) is held by the interact port (sitl/interact.py) and put to the person as a card; the
answer fires one beat later.

- beat 1. **Host:** "let's cook the risotto"
- beat 1. Her ontology on "begin cooking" (asked by the owner): **held nothing against**, goes.
- beat 2. The kitchen started: she notes the cooking goes on.
- beat 11. The world: temperature became **high** here (the thermometer, half a degree a reading).
- beat 11. **Card** (held; answered one beat later)
  - *what it is about:* cooking goes on; temperature is low outside; it is evening; the cooking makes temperature high here; temperature is high here
  - **Nina:** "I see the kitchen is getting warm from cooking while it's cold outside and evening is coming, what would you like to do?"
    - begin the airing
    - begin the cooling
  - **Host chose:** begin the airing
- beat 12. Her ontology proposes **begin airing**: her own: no card offers it.

The airing is not carried out here: this composition has no ventilation member (the Home Assistant plugin is not
in it). In a home with the plugin, the link would carry it to the air card, and its receipt would come back as a reading.
