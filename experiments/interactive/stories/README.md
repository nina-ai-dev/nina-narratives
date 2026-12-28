# Stories (EXPERIMENTAL): where to start

Read these first. Each is short.

| # | story | what to look for |
|---|---|---|
| 1 | `voice-hot-kitchen-steer.md` | Nina is answering a question when her rules offer a choice; the card reaches her mid-answer (pi's Steer), and she asks it in the same breath |
| 2 | `voice-hot-kitchen-async-withdraw.md` | "give me a minute": the offer waits while she keeps reasoning; the room cools; her rules withdraw it: "never mind" |
| 3 | `voice-hot-kitchen-async-later.md` | the same, but the person answers three beats later, and the waiting card is answered |
| 4 | `voice-hot-kitchen.md` | the first voice loop: free speech chooses; the house can't air, so she asks the person; a wish for jazz goes through her gate |
| 5 | `plan-voice-change.md` (Codex) | a dinner plan built together over a long conversation; Elena is late, and the person changes their mind |

The rest are earlier runs, kept as evidence:
- `airing-*`, `cautious-*`, `runtime-today-*`, `interactive-*`: the REPL driver, with choices put to a simulated
  person or the sampler;
- `plan-together-*`: the planning story without a voice;
- `runtime-hot-kitchen.md`: the first card in the runtime, before the voice.

`policy-*` and `sampled-*` predate the driver's fixes and are not committed.

Each runtime story is rendered from its run's `events.jsonl` by `sitl/voice_story.py`. The scenarios are in
`workspaces/persona-kitchen/scenarios/hot-kitchen-*.yaml`. To run one:

```sh
source ~/.cache/nina-sitl/pinned/env.sh
(cd sitl/voice && GOTOOLCHAIN=go1.26.11 GOPROXY=off GOFLAGS=-mod=mod go build -o voice .)
sitl/run.sh workspaces/persona-kitchen/scenarios/hot-kitchen-steer.yaml
python3 sitl/voice_story.py sitl/runs/hot-kitchen-steer-s1/events.jsonl
```

The default voice uses `ollama/gpt-oss:20b` through the OpenAI-compatible endpoint at
`127.0.0.1:11434`. The simulated person uses the same local `gpt-oss:20b`. Archived experiments may use different models.

Run a Google parity check with `--voice-model google/gemini-3.5-flash`. The voice reads the key from
`~/.config/fsttm/gemini.key` and falls back to Google Flash-Lite if Flash errors, times out or returns no answer.
OpenRouter requires an explicit `--voice-model openrouter/google/gemini-3.5-flash` and
`OPENROUTER_API_KEY` in the environment.

[Voice parity results](../VOICE-PARITY.md) give the recorded outcomes and turn times for both providers.
