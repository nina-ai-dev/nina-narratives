# Give me a minute: the offer waits, and the person answers later (EXPERIMENTAL: asynchronous choice)

- beat 1. **Host:** "let's cook the risotto"  → *intent:* `cmd(start)`
- beat 1. *Her ontology on "begin cooking":* held nothing against → goes.
- beat 1. *News to her voice:* begin cooking: goes
  - **Nina:** "I've started the cooking for you. Let me know when you're ready for the next step."
- beat 11. *The world:* temperature became **high** here.
- beat 11. **A choice is offered; the director goes on** (card `offer-1`)
  - *what it is about:* the cooking makes temperature high; cooking goes on; temperature is low outside; what I offer is for temperature being high; it is evening; temperature is high here
  - *options from her rules:* begin the airing | begin the cooling
  - **Nina:** "It's getting a bit warm in here from the cooking, and it's nice and cool outside. Would you like to let some cool air in, or should we start the cooling?"  *(1.4 s)*
  - **Host:** "Hang on, I'm stirring. Give me a minute."  *(0.0 s)*
  - **Nina:** ""  *(0.1 s)*
  - *no answer: the card stays open*
- beat 14. **Host (to Nina):** "Okay Nina, about the heat: just open a window, the AC is too loud."
  - **Nina:** "I'll open the window to let some fresh air in and cool things down."  → *chose* `begin,airing` on the open card `offer-1`
- beat 14. *Her ontology proposes* **begin airing** (her own: no card offers it).
- beat 14. *News to her voice:* the airing was chosen, but no device in this home can begin it: a person would have to (e.g. by hand)
  - **Nina:** "It looks like you'll need to open the window by hand, as I can't do that for you. I hope it helps cool things down while you cook!"

