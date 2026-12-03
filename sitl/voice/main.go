// Command voice is the SITL's voice loop (EXPERIMENTAL): Nina's voice as a pi-core agent (sky-valley/pi, the agent
// core nina-live's System 2 runs on), wired to her rules' choice port the way nina-live's tasks are wired to Metis's
// second loop, through pi's own mechanisms:
//
//   - TransformContext: before each request, HOME now (the home's lines and the open CARD) is put in front of the
//     transcript, replaced every time;
//   - Steer: news from the home (a consequence of the answer) during a run, delivered before the next request;
//   - BeforeToolCall: `choose` requires a reply to the open card. Home card tools require a run begun by the
//     person. The home still applies its own gate to the resulting intent;
//   - tools: `choose` answers the card (the runtime fires it at the member's next beat); `tell_home` carries a new
//     wish of the person's back to the rules as an utterance (the loop's second step).
//
// The SITL drives it over JSON lines on stdin/stdout, one answer per request:
//
//	{"op":"home","lines":[..]}            the home's lines now (no answer needed: {"ok":true})
//	{"op":"card","card":{..}}             a held decision: Nina asks the person → {"say":..}
//	{"op":"hear","text":".."}             the person speaks → {"say":..,"chosen":id|"","told":[..]}
//	{"op":"news","text":".."}             what the home did → {"say":..}
//
// Keys come from the environment (GEMINI_API_KEY); the model from -model (default google/gemini-3.5-flash).
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/sky-valley/pi/agent"
	"github.com/sky-valley/pi/ai"
	_ "github.com/sky-valley/pi/ai/providers" // the providers register themselves
)

type option struct {
	ID    string `json:"id"`
	Words string `json:"words"`
}

type card struct {
	ID       string   `json:"id"`
	Context  []string `json:"context"`
	Question string   `json:"question"`
	Options  []option `json:"options"`
}

type cardTool struct {
	Name        string         `json:"name"`
	Description string         `json:"description"`
	Parameters  map[string]any `json:"parameters"`
}

type req struct {
	Op    string     `json:"op"`
	Cards []cardTool `json:"cards"`
	Lines []string `json:"lines"`
	Card  *card    `json:"card"`
	Text  string   `json:"text"`
}

type out struct {
	Say     string   `json:"say"`
	Chosen  string   `json:"chosen"`
	Told    []string `json:"told,omitempty"`
	Calls   []map[string]any `json:"calls,omitempty"`
	Steered *bool            `json:"steered,omitempty"`
	Landed  int              `json:"landed,omitempty"`   // steered messages the run took up
	Left    int              `json:"leftover,omitempty"` // steered after its last request: not heard, cleared
	Blocked []string `json:"blocked,omitempty"`
	Ms      int64    `json:"ms"`
	Err     string   `json:"error,omitempty"`
	OK      bool     `json:"ok,omitempty"`
}

const system = `You are Nina, the voice of a home companion who lives with the person. You speak briefly and warmly, as in
conversation (one or two sentences), never as a list of system terms.

Your home's rules reason about the home. Sometimes they hold a decision for the person: the CARD in "HOME now", with
what it is about and its options. Then you ask the person, in your words, what they would like: say what you noticed
and why, and offer the options (all of them, none added), each said as a person would say it at home ("let some cool
air in" rather than "begin the airing"). You never decide a card yourself.

When the person answers a card, call "choose" with the id of the option they meant. If they want to wait or decline,
choose the option that means not now if there is one; if their answer is unclear, ask once more. A person asking you
to wait ("give me a minute", "hang on") is not a request for anything: leave the card open and call no tool. If they say something
that is a new wish or request for the home (not an answer to the card), call the home's card for it (music, timers,
the kitchen...) with the person's words; "tell_home" only when no card fits. A question to you ("how long does a
risotto take?") is not a wish for the home: answer it yourself.

After "choose" or "tell_home", say what will happen, never that it is done: you do not act yourself, the home does,
and it tells you in NEWS. NEWS from the home is what the home did; tell the person in a few words only if it matters
to them, and never contradict it.`

type voice struct {
	mu     sync.Mutex
	home   []string
	open   *card
	replyCard string
	fromPerson bool
	chosen string
	told   []string
	calls  []map[string]any
	block  []string
	cards  []agent.AgentTool
	ag     *agent.Agent
	run    chan out // the result of a run going on beside the beats (hear_async), nil when none
	steers int      // messages steered into that run
	active bool     // that run is still talking (under mu)
}

func user(text string) ai.UserMessage {
	return ai.UserMessage{Content: ai.ContentList{ai.TextContent{Text: text}}, Timestamp: time.Now().UnixMilli()}
}

func textOf(m agent.AgentMessage) string {
	var cs ai.ContentList
	switch x := m.(type) {
	case ai.AssistantMessage:
		cs = x.Content
	case *ai.AssistantMessage:
		cs = x.Content
	default:
		return ""
	}
	var b []string
	for _, c := range cs {
		switch t := c.(type) {
		case ai.TextContent:
			b = append(b, t.Text)
		case *ai.TextContent:
			b = append(b, t.Text)
		}
	}
	return strings.TrimSpace(strings.Join(b, " "))
}

func schema(js string) *ai.Schema {
	var s ai.Schema
	s.UnmarshalJSON([]byte(js))
	return &s
}

func (v *voice) homeNow() string {
	v.mu.Lock()
	defer v.mu.Unlock()
	b := []string{"HOME now (the home's systems' current beliefs: read, not said):"}
	b = append(b, v.home...)
	if v.open != nil {
		b = append(b, "", "CARD (a decision held for the person): "+v.open.Question)
		if len(v.open.Context) > 0 {
			b = append(b, "  about: "+strings.Join(v.open.Context, "; "))
		}
		for _, o := range v.open.Options {
			b = append(b, fmt.Sprintf("  option id=%q: %s", o.ID, o.Words))
		}
	} else {
		b = append(b, "", "No card is open.")
	}
	return strings.Join(b, "\n")
}

// cardTools are the home's cards as her tools, as the deployed voice holds them: a call is an intent for that
// member (its arguments, with domain set), carried to the rules at the next beat.
func (v *voice) cardTools(cs []cardTool) []agent.AgentTool {
	var out []agent.AgentTool
	for _, c := range cs {
		c := c
		b, _ := json.Marshal(c.Parameters)
		out = append(out, agent.AgentTool{Name: c.Name, Description: c.Description, Parameters: schema(string(b)),
			Execute: func(ctx context.Context, id string, p map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
				call := map[string]any{"domain": c.Name}
				for k, x := range p {
					call[k] = x
				}
				v.mu.Lock()
				v.calls = append(v.calls, call)
				v.mu.Unlock()
				return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: "passed to the home; it tells you in NEWS what it did"}}}, nil
			}})
	}
	return out
}

func (v *voice) tools() []agent.AgentTool {
	return append([]agent.AgentTool{
		{Name: "choose", Description: "Answer the open card with the option the person meant.",
			Parameters: schema(`{"type":"object","properties":{"option":{"type":"string","description":"the option's id, exactly as the card gives it"}},"required":["option"]}`),
			Execute: func(ctx context.Context, id string, p map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
				o, _ := p["option"].(string)
				v.mu.Lock()
				v.chosen, v.open = o, nil
				v.mu.Unlock()
				return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: "answered; the home will act on it"}}}, nil
			}},
		{Name: "tell_home", Description: "Carry a new wish or request of the person's to the home's rules.",
			Parameters: schema(`{"type":"object","properties":{"text":{"type":"string","description":"the person's words"}},"required":["text"]}`),
			Execute: func(ctx context.Context, id string, p map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
				t, _ := p["text"].(string)
				v.mu.Lock()
				v.told = append(v.told, t)
				v.mu.Unlock()
				return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: "passed to the home"}}}, nil
			}},
	}, v.cards...)
}

func (v *voice) beforeToolCall(_ context.Context, call agent.BeforeToolCallContext) *agent.BeforeToolCallResult {
	v.mu.Lock()
	defer v.mu.Unlock()

	switch name := call.ToolCall.Name; name {
	case "tell_home":
		return nil
	case "choose":
		option, _ := call.Args["option"].(string)
		if v.replyCard != "" && v.open != nil && v.open.ID == v.replyCard {
			for _, candidate := range v.open.Options {
				if candidate.ID == option {
					return nil
				}
			}
		}
		v.block = append(v.block, option)
		return &agent.BeforeToolCallResult{Block: true, Reason: "choose only an option of the open card in response to the person"}
	default:
		if !v.fromPerson {
			for _, card := range v.cards {
				if card.Name == name {
					v.block = append(v.block, name)
					return &agent.BeforeToolCallResult{Block: true, Reason: "a home card can be called only in a run the person started"}
				}
			}
		}
		return nil
	}
}

func main() {
	model := flag.String("model", "openrouter/google/gemini-3.5-flash", "provider/model in pi's catalog (openrouter: its key, OPENROUTER_API_KEY)")
	flag.Parse()
	prov, id, _ := strings.Cut(*model, "/")
	m := ai.GetModel(prov, id)
	if m == nil {
		fmt.Fprintf(os.Stderr, "voice: no model %s in pi's catalog\n", *model)
		os.Exit(2)
	}
	v := &voice{}
	timeout := 45000
	v.ag = agent.NewAgent(agent.AgentOptions{
		InitialState: &agent.AgentState{SystemPrompt: system, Model: m, Tools: v.tools(), ThinkingLevel: "low"},
		GetApiKey: func(p string) string {
			if p == "google" {
				return os.Getenv("GEMINI_API_KEY")
			}
			return os.Getenv(strings.ToUpper(p) + "_API_KEY")
		},
		TimeoutMs:    timeout,
		SteeringMode: agent.QueueAll,
		TransformContext: func(ctx context.Context, ms []agent.AgentMessage) []agent.AgentMessage {
			return append([]agent.AgentMessage{user(v.homeNow())}, ms...)
		},
		BeforeToolCall: v.beforeToolCall,
	})
	var said []string
	v.ag.Subscribe(func(_ context.Context, e agent.AgentEvent) error {
		if os.Getenv("VOICE_DEBUG") != "" {
			b, _ := json.Marshal(e.Message)
			fmt.Fprintf(os.Stderr, "ev %s %.3000s\n", e.Type, b)
		}
		if e.Type == agent.EvMessageEnd {
			if t := textOf(e.Message); t != "" {
				v.mu.Lock()
				said = append(said, t)
				v.mu.Unlock()
			}
		}
		return nil
	})
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 1<<20), 1<<20)
	enc := json.NewEncoder(os.Stdout)
	for in.Scan() {
		var r req
		if err := json.Unmarshal(in.Bytes(), &r); err != nil {
			enc.Encode(out{Err: err.Error()})
			continue
		}
		if r.Op == "cards" {
			v.cards = v.cardTools(r.Cards)
			v.ag.SetTools(v.tools())
			enc.Encode(out{OK: true})
			continue
		}
		if r.Op == "home" {
			v.mu.Lock()
			v.home = r.Lines
			v.mu.Unlock()
			enc.Encode(out{OK: true})
			continue
		}
		if r.Op == "wait" { // the run beside the beats, finished: its result (or ok, when none)
			if v.run == nil {
				enc.Encode(out{OK: true})
				continue
			}
			o := <-v.run
			v.run = nil
			enc.Encode(o)
			continue
		}
		if r.Op == "steer" { // a card or news while a run goes on: pi's Steer, before the run's next request
			v.mu.Lock()
			st := v.run != nil && v.active
			if st {
				op := r.Text
				if r.Card != nil {
					v.open = r.Card
					op = "(A new decision card is open now: the CARD in HOME now. When you have answered the person, ask " +
						"them this card's question.)"
				} else {
					op = "NEWS from the home (not said by the person): " + r.Text
				}
				v.ag.Steer(user(op))
				v.steers++
			}
			v.mu.Unlock()
			enc.Encode(out{OK: true, Steered: &st})
			continue
		}
		if v.run != nil {
			enc.Encode(out{Err: "collect the current voice run before starting another"})
			continue
		}
		async := r.Op == "hear_async"
		if async {
			r.Op = "hear"
		}
		v.mu.Lock()
		said, v.chosen, v.told, v.block, v.calls = nil, "", nil, nil, nil
		v.fromPerson = r.Op == "hear"
		v.replyCard = ""
		if v.fromPerson && v.open != nil {
			v.replyCard = v.open.ID
		}
		v.mu.Unlock()
		var text string
		switch r.Op {
		case "card":
			v.mu.Lock()
			v.open = r.Card
			v.mu.Unlock()
			if r.Card == nil {
				enc.Encode(out{Err: "card request needs a card"})
				continue
			}
			words := make([]string, 0, len(r.Card.Options))
			for _, option := range r.Card.Options {
				words = append(words, option.Words)
			}
			text = fmt.Sprintf("(A new decision card %q is open now, even if the previous card was answered. "+
				"Ask the person this card's question and wait for their reply. Question: %s Options: %s.)",
				r.Card.ID, r.Card.Question, strings.Join(words, " | "))
		case "hear":
			text = r.Text
		case "news":
			text = "NEWS from the home (not said by the person): " + r.Text
		case "withdraw":
			v.mu.Lock()
			v.open = nil
			v.mu.Unlock()
			text = "NEWS from the home (not said by the person): the decision you asked about is withdrawn, it no longer helps: " +
				r.Text + ". If you asked the person and they have not answered, tell them in a few words."
		default:
			enc.Encode(out{Err: "unknown op " + r.Op})
			continue
		}
		do := func() out {
			t0 := time.Now()
			ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
			err := v.ag.Prompt(ctx, text)
			v.ag.WaitForIdle()
			cancel()
			v.mu.Lock()
			o := out{Say: strings.Join(said, " "), Chosen: v.chosen, Told: v.told, Calls: v.calls, Blocked: v.block, Ms: time.Since(t0).Milliseconds()}
			v.mu.Unlock()
			if err != nil {
				o.Err = err.Error()
			}
			return o
		}
		if async { // the run goes on beside the beats; "steer" reaches it, "wait" collects it
			ch := make(chan out, 1)
			v.run, v.steers, v.active = ch, 0, true
			go func() {
				o := do()
				v.mu.Lock()
				v.active = false
				steers := v.steers
				v.mu.Unlock()
				left := len(v.ag.PeekQueuedMessages())
				if left > 0 { // steered after the run's last poll: it was never heard
					v.ag.ClearSteeringQueue()
				}
				o.Landed, o.Left = steers-left, left
				ch <- o
			}()
			enc.Encode(out{OK: true})
			continue
		}
		enc.Encode(do())
	}
}
