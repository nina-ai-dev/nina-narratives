// Configuration 6 of the suite: the same JSON-lines protocol as ../runner.go, but the task runs inside her ring.
// Her core is opened on a catalog (the semantic world and her composed Metis rules); the task runner gets her own
// tools beside the household's (consider: what is said of the world, lifted to her rules; plan; explain), and her
// rules' verdict steers each turn (tasks.Config.Round: a pursuit's budget, its progress, a person asked). Build it
// in nina-live's module, as runner.go:
//
//	(cd "$NINA_LIVE" && go build -o "$BENCH_DIR/established/local/nina-ring" "$BENCH_DIR/nina/ring/main.go")
//
// It reads NINA_BENCH_PROVIDER, NINA_BENCH_MODEL and NINA_BENCH_KEYFILE as runner.go does, and:
//
//	NINA_BENCH_CATALOG   nina-live's catalog (catalog/, its domains built: ./build.sh)
//	NINA_BENCH_ONTOLOGY  nina-narratives' ontology/ (her rules' gate and pursuits)
//	NINA_BENCH_MAP       a home map (optional: the catalog's own)
//	METISC               metis-lang's metisc
//
// Not yet here (marked, not hidden): the household's writes still go through its own "set" command, not through her
// home provider and the agency gate; the fixture's devices have no roles in her map. Her device acts (the rules' own,
// Device.Do) are written to stderr, never to the household: a rule that acts on a device the fixture does not have
// shows there, not as a pass.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"github.com/nina-ai-dev/nina-core/core"
	nlog "github.com/nina-ai-dev/nina-core/log"
	"github.com/nina-ai-dev/nina-core/tasks"
)

type brief struct {
	Mode, System, Prompt string
}

// voice: her voice is not in the bench; what her loop would say to it goes to stderr
type voice struct{}

func (voice) Context(key, line string) { fmt.Fprintf(os.Stderr, "context %s: %s\n", key, line) }
func (voice) Note(level, text string) error {
	fmt.Fprintf(os.Stderr, "note %s: %s\n", level, text)
	return nil
}

// device: her rules' own acts, shown, not performed (the fixture has no roles in her map)
type device struct{}

func (device) Do(kind, role, op string, value any) bool {
	fmt.Fprintf(os.Stderr, "device %s %s %s %v (not performed: no role in the fixture)\n", kind, role, op, value)
	return false
}

func run() error {
	input := bufio.NewReader(os.Stdin)
	output := json.NewEncoder(os.Stdout)
	var io sync.Mutex // the household's turn: one command, one answer
	var b brief
	line, err := input.ReadBytes('\n')
	if err != nil {
		return err
	}
	if err := json.Unmarshal(line, &b); err != nil {
		return err
	}
	root := os.Getenv("NINA_BENCH_CATALOG")
	if root == "" {
		return fmt.Errorf("NINA_BENCH_CATALOG: nina-live's catalog, its domains built")
	}
	dir, err := os.MkdirTemp("", "nina-ring-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)
	L, err := nlog.Open(filepath.Join(dir, "nina.db"))
	if err != nil {
		return err
	}
	defer L.Close()
	tc := &tasks.Config{Provider: os.Getenv("NINA_BENCH_PROVIDER"), Model: os.Getenv("NINA_BENCH_MODEL"),
		KeyFile: os.Getenv("NINA_BENCH_KEYFILE"), System: b.System, MaxTurns: 17, Timeout: 3 * time.Minute}
	if b.Mode == "delegate" {
		tc.Tools = []tasks.Tool{{Name: "household", Bound: true,
			Description: "Send one read KEY, set KEY VALUE, or ask resident command to the simulated household.",
			Parameters:  map[string]any{"type": "object", "properties": map[string]any{"command": map[string]any{"type": "string"}}, "required": []string{"command"}},
			Call: func(ctx context.Context, args map[string]any) (string, string) {
				cmd, ok := args["command"].(string)
				if !ok || strings.ContainsAny(cmd, "\r\n") {
					return "error", "Expected one command"
				}
				io.Lock()
				defer io.Unlock()
				if err := output.Encode(map[string]string{"command": cmd}); err != nil {
					return "error", err.Error()
				}
				var result string
				line, err := input.ReadBytes('\n')
				if err != nil || json.Unmarshal(line, &result) != nil {
					return "error", "Proctor disconnected"
				}
				return "ok", result
			}}}
	}
	ctx, stop := context.WithCancel(context.Background())
	defer stop()
	k, err := core.Open(ctx, core.Config{Log: L, Root: root, Map: os.Getenv("NINA_BENCH_MAP"), Metisc: os.Getenv("METISC"),
		Composed: true, Device: device{}, Ontology: os.Getenv("NINA_BENCH_ONTOLOGY"), Code: "bench", Tasks: tc})
	if err != nil {
		return err
	}
	k.SetVoice(voice{})
	if k.Tasks == nil {
		return fmt.Errorf("her core opened without a task runner")
	}
	// her own tools, as the app gives them to the task runner (app/app.go): the lift, the planner, the explainer
	if t, ok := k.ConsiderTool(); ok {
		k.Tasks.AddTool(t)
	} else {
		fmt.Fprintln(os.Stderr, "ring: no consider tool (no ontology?): this run is not configuration 6")
	}
	if t, err := k.PlanTool(); err == nil {
		k.Tasks.AddTool(t)
	}
	k.Tasks.AddTool(k.ExplainTool())
	go k.Run(ctx, 500*time.Millisecond)
	var answer string
	switch b.Mode {
	case "ask":
		actx, cancel := context.WithTimeout(ctx, tc.Timeout)
		defer cancel()
		answer, err = k.Tasks.Ask(actx, b.System, b.Prompt)
	case "delegate":
		task := k.Tasks.Delegate(b.Prompt, tasks.Quiet)
		<-task.Done
		answer, err = task.Result, task.Err
	default:
		return fmt.Errorf("unknown benchmark mode %q", b.Mode)
	}
	if err != nil {
		return err
	}
	io.Lock()
	defer io.Unlock()
	return output.Encode(map[string]string{"answer": answer})
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
