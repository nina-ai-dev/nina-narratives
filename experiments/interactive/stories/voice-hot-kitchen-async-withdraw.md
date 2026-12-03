# Give me a minute: the offer waits, and is withdrawn when the room cools (EXPERIMENTAL: asynchronous choice)

- beat 1. **Host:** "let's cook the risotto"  → *intent:* `cmd(start)`
- beat 1. *Her ontology on "begin cooking":* held nothing against → goes.
- beat 1. *News to her voice:* begin cooking: goes
  - **Nina:** "The cooking session has started. Let me know if you need help with the next step or setting a timer!"
- beat 11. *The world:* temperature became **high** here.
- beat 11. **A choice is offered; the director goes on** (card `offer-1`)
  - *what it is about:* the cooking makes temperature high; cooking goes on; temperature is low outside; what I offer is for temperature being high; it is evening; temperature is high here
  - *options from her rules:* begin the airing | begin the cooling
  - **Nina:** "It's getting a bit warm in here while you're cooking, and it's cool outside. Would you like to let some cool air in, or turn on the cooling?"  *(1.2 s)*
  - **Host:** "Hang on, I'm stirring. Give me a minute."  *(0.0 s)*
  - **Nina:** "Take your time! Just let me know when you're ready."  *(1.2 s)*
  - *no answer: the card stays open*
- beat 21. *The world:* temperature became **fair** here.
- beat 21. *Her rules withdraw the offer* (card `offer-1`): temperature is no longer high.
  - **Nina:** "Never mind about the temperature—it looks like it's cooled down in here now!"

