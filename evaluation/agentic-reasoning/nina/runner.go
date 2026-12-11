// The benchmark's JSON-lines adapter to Nina's task runner. Build in nina-live's module.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/nina-ai-dev/nina-live/tasks"
)

type brief struct {
	Mode, System, Prompt string
}

func run() error {
	input := bufio.NewReader(os.Stdin)
	output := json.NewEncoder(os.Stdout)
	var b brief
	line, err := input.ReadBytes('\n')
	if err != nil {
		return err
	}
	if err := json.Unmarshal(line, &b); err != nil {
		return err
	}
	config := tasks.Config{Provider: os.Getenv("NINA_BENCH_PROVIDER"), Model: os.Getenv("NINA_BENCH_MODEL"),
		KeyFile: os.Getenv("NINA_BENCH_KEYFILE"), System: b.System, MaxTurns: 17, Timeout: 3 * time.Minute}
	if b.Mode == "delegate" {
		config.Tools = []tasks.Tool{{Name: "household", Description: "Send one read KEY, set KEY VALUE, or ask resident command to the simulated household.",
			Parameters: map[string]any{"type": "object", "properties": map[string]any{"command": map[string]any{"type": "string"}}, "required": []string{"command"}},
			Call: func(ctx context.Context, args map[string]any) (string, string) {
				cmd, ok := args["command"].(string)
				if !ok || strings.ContainsAny(cmd, "\r\n") {
					return "error", "Expected one command"
				}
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
	runner, err := tasks.New(config)
	if err != nil {
		return err
	}
	var answer string
	switch b.Mode {
	case "ask":
		ctx, cancel := context.WithTimeout(context.Background(), config.Timeout)
		defer cancel()
		answer, err = runner.Ask(ctx, b.System, b.Prompt)
	case "delegate":
		task := runner.Delegate(b.Prompt, tasks.Quiet)
		<-task.Done
		answer, err = task.Result, task.Err
	default:
		return fmt.Errorf("unknown benchmark mode %q", b.Mode)
	}
	if err != nil {
		return err
	}
	return output.Encode(map[string]string{"answer": answer})
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
