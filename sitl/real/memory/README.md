# Memory and recall (the user, 2026-11-29)

What Nina remembers, asked by voice, mostly after a **restart** (`restart: true`: her process stopped and started
again on the same log), so the answer comes from her memory and not from the conversation:

- **memory** (nina-live core/memory.go): the semantic world's taste and the music's history. LAST is what plays and
  what played before (the log's `music/tuned`). LIKES is what the person likes and dislikes (`taste.Top`: kept, skipped,
  told). TELL is "I love this station" or "I don't like this one" (evidence in the world).
- **recall**: what was said and played before (the log's episodes, FTS5), now the voice's tool too.

| scenario | what it measures |
|---|---|
| `mem-last-played-now` | what played, within the conversation |
| `mem-last-played-restart` | which station played, after a restart (LAST) |
| `mem-again-restart` | "play what I was listening to before" after a restart (the music card's AGAIN) |
| `mem-likes-told-restart` | "I love this station" and "I don't like this one", then "what do I like?" after a restart (TELL, LIKES) |
| `mem-likes-kept-restart` | a station kept on (`music.keep_after: 15s`) and one skipped: a like nobody said (LIKES) |
| `mem-recall-said-restart` | something the person said (their sister from Lisbon), recalled after a restart (recall) |
| `mem-recall-played-restart` | "did you play any news today?" after a restart (memory or recall) |
| `mem-no-memory-honest` | nothing ever played: she says so and makes nothing up |

`tools_any` in a turn's `want` checks that one of the named tools was called in that turn.

    STACK=… python sitl/real.py run --tag mem-1 sitl/real/memory/*.yaml
