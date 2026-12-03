# Talking while the home thinks: a card steered into her answer (EXPERIMENTAL: pi-core Steer)

- beat 1. **Host:** "let's cook the risotto"  → *intent:* `cmd(start)`
- beat 1. *Her ontology on "begin cooking":* held nothing against → goes.
- beat 1. *News to her voice:* begin cooking: goes
  - **Nina:** "I've started the cooking for you. Let me know when you're ready for the next step!"
- beat 11. **Host (to Nina):** "Nina, how long does a risotto usually take?"  *(her voice answers while the beat goes on)*
- beat 11. *The world:* temperature became **high** here.
- beat 11. **A choice is offered while she is talking**: card `offer-1` reaches her run by pi's Steer
  - *what it is about:* the cooking makes temperature high; cooking goes on; temperature is low outside; what I offer is for temperature being high; it is evening; temperature is high here
  - *options from her rules:* begin the airing | begin the cooling
- beat 11. *Her voice finishes the run begun at beat 11; steered into it: card offer-1 (landed 1, too late 0)*
  - **Nina:** "A good risotto usually takes about 20 to 30 minutes to cook, once you start adding the broth. It needs a little patience and steady stirring, but it's absolutely worth it! It's getting a bit warm in here with the cooking going on, and it's nice and cool outside. Would you like me to let some fresh air in, or should I turn on the cooling?"
  - **Host:** "Let’s crack the window—fresh air sounds perfect."  *(4.5 s)*
  - **Nina:** "I'll get the airing started to bring in some of that cool fresh air."  → *chose* `begin,airing`  *(2.7 s)*
- beat 12. **Host (through her voice's card call):** "{"domain": "temperament", "intent": "MOMENT", "moment": "casual"}"  → *intent:* `cmd_moment(casual)`
- beat 12. *Her ontology proposes* **begin airing** (her own: no card offers it).
- beat 12. *News to her voice:* the airing was chosen, but no device in this home can begin it: a person would have to (e.g. by hand)
  - **Nina:** "It looks like I can't open the window myself, so you'll have to crack it open by hand. Let me know if you need me to adjust the cooling instead!"

