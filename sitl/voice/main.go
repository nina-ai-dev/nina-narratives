// Command voice is the SITL's voice loop (EXPERIMENTAL): Nina's voice as a pi-core agent (sky-valley/pi, the agent
// core nina-live's System 2 runs on), wired to her rules' choice port the way nina-live's tasks are wired to Metis's
// second loop, through pi's own mechanisms:
//
//   - TransformContext: before each request, HOME now (the home's lines and the open CARD) is put in front of the
//     transcript, replaced every time;
//   - Steer: news from the home (a consequence of the answer) during a run, delivered before the next request;
//   - BeforeToolCall: send each interpretation, its turn and evidence to the dialogue
//     gate on the inherited socket. A noncommitted verdict goes back to pi as a refusal.
//
// The host drives speech over stdin/stdout. Only the dialogue gate submits an action.
//
// The local Ollama endpoint is the default. Google uses ~/.config/fsttm/gemini.key. An explicit OpenRouter model uses OPENROUTER_API_KEY.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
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
	ID         string   `json:"id"`
	Generation string   `json:"generation"`
	Context    []string `json:"context"`
	Question   string   `json:"question"`
	Options    []option `json:"options"`
}

type cardTool struct {
	Name        string         `json:"name"`
	Description string         `json:"description"`
	Parameters  map[string]any `json:"parameters"`
}

type req struct {
	Op    string     `json:"op"`
	Turn  string     `json:"turn"`
	Cards []cardTool `json:"cards"`
	Lines []string   `json:"lines"`
	Card  *card      `json:"card"`
	Text  string     `json:"text"`
}

type out struct {
	Say     string   `json:"say"`
	Models  []string `json:"models,omitempty"`
	Steered *bool    `json:"steered,omitempty"`
	Landed  int      `json:"landed,omitempty"`   // steered messages the run took up
	Left    int      `json:"leftover,omitempty"` // steered after its last request: not heard, cleared
	Blocked []string `json:"blocked,omitempty"`
	Stubbed []string `json:"stubbed,omitempty"` // her tools outside the SITL that the run called (herTools)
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

The temperament card's MOMENT is your silent reading of the conversation. Call it when appropriate before you answer. It needs no quote. For a request or a card answer, supply evidence: quote the words of the current speaker that support it. In also, list every other step their reply mentions. A yes followed by a different action still names that other step. Ask which step they mean if the gate returns clarify.

After "choose" or "tell_home", say what was requested, never that it is done: you do not act yourself, the home does,
and it tells you in NEWS. NEWS from the home is what the home did; tell the person in a few words only if it matters
to them, and never contradict it.`

// herSetup is her release's own voice setup (sitl/voice/setup-personality.json: fsttm-live's FSTTM_SETUP_FILE from a
// throwaway Nina): her system instruction and every tool declaration as her voice gets them (the user, 2026-12-19:
// "Init toolchain should be the same as release"). With -setup, the SITL's voice is given these, not its own.
type herSetup struct {
	System string `json:"system"`
	Tools  []struct {
		Name        string         `json:"name"`
		Description string         `json:"description"`
		Parameters  map[string]any `json:"parametersJsonSchema"`
	} `json:"tools"`
}

// systemOf: her release's system instruction when a setup is given, else the SITL's own.
func systemOf(s *herSetup) string {
	if s != nil {
		return s.System
	}
	return system
}

type voice struct {
	setup     *herSetup
	stubbed   []string // her tools the SITL does not simulate, called this run (answered so, never done)
	mu        sync.Mutex
	home      []string
	open      *card
	replyCard *card
	turn      string
	judge     func(map[string]any) (map[string]string, error)
	block     []string
	cards     []agent.AgentTool
	ag        *agent.Agent
	run       chan out // the result of a run going on beside the beats (hear_async), nil when none
	steers    int      // messages steered into that run
	active    bool     // that run is still talking (under mu)
}

func user(text string) ai.UserMessage {
	return ai.UserMessage{Content: ai.ContentList{ai.TextContent{Text: text}}, Timestamp: time.Now().UnixMilli()}
}

const (
	defaultModel = "ollama/gpt-oss:20b"
	googleFlash  = "google/gemini-3.5-flash"
	fallbackID   = "gemini-3.5-flash-lite"
)

func assistantMessage(m agent.AgentMessage) *ai.AssistantMessage {
	switch x := m.(type) {
	case ai.AssistantMessage:
		return &x
	case *ai.AssistantMessage:
		return x
	default:
		return nil
	}
}

func textOf(message *ai.AssistantMessage) string {
	var lines []string
	for _, c := range message.Content {
		switch t := c.(type) {
		case ai.TextContent:
			lines = append(lines, t.Text)
		case *ai.TextContent:
			lines = append(lines, t.Text)
		}
	}
	return strings.TrimSpace(strings.Join(lines, " "))
}

// The SITL consumes complete utterances. Try Lite before exposing any text or
// tool call from the failed request, so pi executes at most one result.
func flashWithFallback(lite *ai.Model, complete func(context.Context, *ai.Model, ai.Context, *ai.SimpleStreamOptions) *ai.AssistantMessage) agent.StreamFn {
	return func(ctx context.Context, model *ai.Model, transcript ai.TranscriptContext, opts *ai.SimpleStreamOptions) *ai.AssistantMessageEventStream {
		request := ai.Context{Messages: transcript.Messages}
		// Pi's Google adapter does not apply its TimeoutMs to HTTP.
		attempt := func(m *ai.Model) (*ai.AssistantMessage, bool) {
			requestCtx, cancel := context.WithTimeout(ctx, 15*time.Second)
			defer cancel()
			message := complete(requestCtx, m, request, opts)
			return message, requestCtx.Err() == context.DeadlineExceeded
		}
		// Google signs tool calls for the model that made them. Continue an open
		// tool exchange with that model, including one started on Flash-Lite.
		continuing := len(request.Messages) > 0 && request.Messages[len(request.Messages)-1].MessageRole() == ai.RoleToolResult
		if continuing {
			for i := len(request.Messages) - 2; i >= 0; i-- {
				if prior := assistantMessage(request.Messages[i]); prior != nil {
					if prior.Model == lite.ID {
						model = lite
					}
					break
				}
			}
		}
		result, timedOut := attempt(model)
		if !continuing && ctx.Err() == nil && (timedOut || result == nil || result.StopReason == ai.StopError || emptySpeech(result)) {
			result, _ = attempt(lite)
		}
		if result == nil || emptySpeech(result) {
			return ai.ErrorStream(model, fmt.Errorf("Google returned an empty response"))
		}
		stream := ai.NewAssistantMessageEventStream()
		if result.StopReason == ai.StopError || result.StopReason == ai.StopAborted {
			stream.Push(ai.AssistantMessageEvent{Type: ai.EventError, Reason: result.StopReason, Error: result})
		} else {
			stream.Push(ai.AssistantMessageEvent{Type: ai.EventDone, Reason: result.StopReason, Message: result})
		}
		return stream
	}
}

func emptySpeech(message *ai.AssistantMessage) bool {
	if message.StopReason != ai.StopStop || textOf(message) != "" {
		return false
	}
	for _, c := range message.Content {
		switch c.(type) {
		case ai.ToolCall, *ai.ToolCall:
			return false
		}
	}
	return true
}

func voiceKey(provider string) (string, error) {
	if provider == "ollama" {
		return "ollama", nil // The local OpenAI-compatible endpoint requires no credential.
	}
	if provider != "google" {
		return os.Getenv(strings.ToUpper(provider) + "_API_KEY"), nil
	}
	dir, err := os.UserHomeDir()
	if err != nil {
		return "", err
	}
	b, err := os.ReadFile(filepath.Join(dir, ".config", "fsttm", "gemini.key"))
	if err != nil {
		return "", err
	}
	key := strings.TrimSpace(string(b))
	if key == "" {
		return "", fmt.Errorf("empty Gemini key file")
	}
	return key, nil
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
		out = append(out, proposalTool(c.Name, c.Description, c.Parameters))

	}
	return out
}

// Pi calls the dialogue gate synchronously, so a clarification reaches this same spoken turn.
func proposalTool(name, description string, parameters map[string]any) agent.AgentTool {
	props := parameters["properties"].(map[string]any)
	props["evidence"] = map[string]any{"type": "string", "description": "Quote the person's words supporting this call."}
	props["also"] = map[string]any{"type": "array", "items": map[string]string{"type": "string"}, "description": "Other steps named by those words."}
	encoded, _ := json.Marshal(parameters)
	return agent.AgentTool{Name: name, Description: description, Parameters: schema(string(encoded)), ExecutionMode: agent.ToolSequential,
		Execute: func(_ context.Context, _ string, _ map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
			return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: "Interpretation submitted; wait for the home's verdict."}}}, nil
		}}
}

func (v *voice) tools() []agent.AgentTool {
	if v.setup != nil {
		return v.herTools()
	}
	param := func(key string) map[string]any {
		return map[string]any{"type": "object", "properties": map[string]any{key: map[string]string{"type": "string"}}, "required": []string{key, "evidence"}}
	}
	return append([]agent.AgentTool{
		proposalTool("choose", "Answer with the exact option ID.", param("option")),
		proposalTool("tell_home", "Pass a new open-ended request to the home's task runner.", param("text")),
	}, v.cards...)
}

// herTools: her release's tools as declared. Her rules' cards (home_*) and choose are proposals to the dialogue gate,
// as in her runtime; a card her release does not carry (an older composition's) is declared as cardTools does. Every
// other tool of hers (her notes, lists, calendar, the web...) is outside the SITL: its call is recorded and answered
// that nothing was done, so a run never counts it as a deed.
func (v *voice) herTools() []agent.AgentTool {
	var out []agent.AgentTool
	have := map[string]bool{}
	for _, t := range v.setup.Tools {
		have[t.Name] = true
		params := t.Parameters
		if params == nil {
			params = map[string]any{"type": "object", "properties": map[string]any{}}
		}
		encoded, _ := json.Marshal(params)
		name := t.Name
		if name == "choose" || strings.HasPrefix(name, "home_") {
			out = append(out, agent.AgentTool{Name: name, Description: t.Description, Parameters: schema(string(encoded)), ExecutionMode: agent.ToolSequential,
				Execute: func(_ context.Context, _ string, _ map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
					return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: "Interpretation submitted; wait for the home's verdict."}}}, nil
				}})
			continue
		}
		out = append(out, agent.AgentTool{Name: name, Description: t.Description, Parameters: schema(string(encoded)), ExecutionMode: agent.ToolSequential,
			Execute: func(_ context.Context, _ string, _ map[string]any, _ agent.ToolUpdateFunc) (agent.AgentToolResult, error) {
				v.mu.Lock()
				v.stubbed = append(v.stubbed, name)
				v.mu.Unlock()
				return agent.AgentToolResult{Content: ai.ContentList{ai.TextContent{Text: name + " is not part of this simulation: nothing was done."}}}, nil
			}})
	}
	for _, c := range v.cards {
		if !have["home_"+c.Name] && !have[c.Name] {
			c.Name = "home_" + c.Name
			out = append(out, c)
		}
	}
	return out
}

func (v *voice) beforeToolCall(_ context.Context, call agent.BeforeToolCallContext) *agent.BeforeToolCallResult {
	v.mu.Lock()
	defer v.mu.Unlock()
	name := call.ToolCall.Name
	if v.setup != nil && name != "choose" && !strings.HasPrefix(name, "home_") {
		return nil // not a proposal: her tool outside the SITL (herTools)
	}
	acts := map[string]bool{"evidence": true, "also": true, "act": true, "said_to": true}
	args := map[string]any{}
	for k, arg := range call.Args {
		if !acts[k] {
			args[k] = arg
		}
	}
	name = strings.TrimPrefix(name, "home_") // her card's tool is home_<member>: the gate and the home name the member
	also := call.Args["also"]
	if also == nil {
		also = []string{}
	}
	p := map[string]any{"turn": v.turn, "kind": "request", "tool": name, "args": args, "evidence": call.Args["evidence"], "also": also}
	if a, ok := call.Args["act"]; ok {
		p["act"], p["said_to"] = a, call.Args["said_to"]
	}
	if name == "choose" {
		p["kind"] = "answer"
		p["option"] = args["option"]
		if v.replyCard != nil {
			p["card"] = v.replyCard.ID
			p["generation"] = v.replyCard.Generation
		}
	}
	verdict, err := v.judge(p)
	if err != nil || verdict["outcome"] != "committed" {
		reason := verdict["outcome"] + ": " + verdict["reason"]
		if err != nil {
			reason = "dialogue gate unavailable"
		}
		v.block = append(v.block, name)
		return &agent.BeforeToolCallResult{Block: true, Reason: reason}
	}
	if name == "choose" {
		v.open = nil
	}
	return nil
}

func main() {
	model := flag.String("model", defaultModel, "provider/model in pi's catalog (OpenRouter requires an explicit model)")
	gateFD := flag.Int("gate-fd", -1, "inherited dialogue gate socket")
	setupFile := flag.String("setup", "", "her release's voice setup (sitl/voice/setup-personality.json): her system instruction and tools")
	flag.Parse()
	var setup *herSetup
	if *setupFile != "" {
		b, err := os.ReadFile(*setupFile)
		if err == nil {
			setup = &herSetup{}
			err = json.Unmarshal(b, setup)
		}
		if err != nil {
			fmt.Fprintf(os.Stderr, "voice: setup %s: %v\n", *setupFile, err)
			os.Exit(2)
		}
	}
	prov, id, _ := strings.Cut(*model, "/")
	m := ai.GetModel(prov, id)
	if prov == "ollama" && id != "" {
		m = &ai.Model{
			ID: id, Name: id, Api: "openai-completions", Provider: "ollama",
			BaseURL: "http://127.0.0.1:11434/v1", Input: []string{"text"},
			ContextWindow: 32768, MaxTokens: 1536, // her setup alone is ~13k tokens; the server's context is 32k
			Compat: json.RawMessage(`{"supportsDeveloperRole":false,"supportsStore":false}`),
		}
	}
	if m == nil {
		fmt.Fprintf(os.Stderr, "voice: no model %s in pi's catalog\n", *model)
		os.Exit(2)
	}
	key, err := voiceKey(prov)
	if err != nil {
		fmt.Fprintf(os.Stderr, "voice: %v\n", err)
		os.Exit(2)
	}
	scrub := func(s string) string {
		if key != "" {
			return strings.ReplaceAll(s, key, "[redacted]")
		}
		return s
	}
	var stream agent.StreamFn
	if *model == googleFlash {
		lite := ai.GetModel("google", fallbackID)
		if lite == nil {
			fmt.Fprintln(os.Stderr, "voice: Google Flash-Lite missing from pi's catalog")
			os.Exit(2)
		}
		stream = flashWithFallback(lite, ai.CompleteSimple)
	}
	fd := *gateFD
	if fd < 0 {
		fmt.Fprintln(os.Stderr, "voice needs a dialogue gate")
		os.Exit(2)
	}
	pipe := os.NewFile(uintptr(fd), "dialogue-gate")
	defer pipe.Close()
	send, recv := json.NewEncoder(pipe), json.NewDecoder(pipe)
	v := &voice{setup: setup, judge: func(p map[string]any) (map[string]string, error) {
		if err := send.Encode(p); err != nil {
			return nil, err
		}
		var verdict map[string]string
		err := recv.Decode(&verdict)
		return verdict, err
	}}
	timeout := 45000
	maxTokens := 1536
	v.ag = agent.NewAgent(agent.AgentOptions{
		InitialState: &agent.AgentState{SystemPrompt: systemOf(setup), Model: m, Tools: v.tools(), ThinkingLevel: "low"},
		GetApiKey:    func(string) string { return key },
		StreamFn:     stream,
		TimeoutMs:    timeout,
		MaxTokens:    &maxTokens,
		SteeringMode: agent.QueueAll,
		TransformContext: func(ctx context.Context, ms []agent.AgentMessage) []agent.AgentMessage {
			return append([]agent.AgentMessage{user(v.homeNow())}, ms...)
		},
		BeforeToolCall: v.beforeToolCall,
	})
	var said, models []string
	var responseError string
	v.ag.Subscribe(func(_ context.Context, e agent.AgentEvent) error {
		if os.Getenv("VOICE_DEBUG") != "" {
			b, _ := json.Marshal(e.Message)
			fmt.Fprintf(os.Stderr, "ev %s %.3000s\n", e.Type, scrub(string(b)))
		}
		if e.Type == agent.EvMessageEnd {
			message := assistantMessage(e.Message)
			if message == nil {
				return nil
			}
			v.mu.Lock()
			defer v.mu.Unlock()
			models = append(models, message.Model)
			if message.StopReason == ai.StopError || message.StopReason == ai.StopAborted {
				responseError = scrub(message.ErrorMessage)
				if responseError == "" {
					responseError = string(message.StopReason)
				}
			}
			if t := textOf(message); t != "" {
				said = append(said, scrub(t))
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
		said, models, v.block, v.stubbed, responseError = nil, nil, nil, nil, ""
		v.turn = ""
		if r.Op == "hear" {
			v.turn = r.Turn
		}
		v.replyCard = nil
		if v.turn != "" && v.open != nil {
			v.replyCard = v.open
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
			o := out{Say: strings.Join(said, " "), Models: models, Err: responseError, Blocked: v.block, Stubbed: v.stubbed, Ms: time.Since(t0).Milliseconds()}
			v.mu.Unlock()
			if err != nil {
				o.Err = scrub(err.Error())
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
