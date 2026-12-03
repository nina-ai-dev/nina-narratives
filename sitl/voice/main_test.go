package main

import (
	"context"
	"github.com/sky-valley/pi/agent"
	"github.com/sky-valley/pi/ai"
	"testing"
)

func TestEveryAskingToolUsesDialogueVerdict(t *testing.T) {
	for _, name := range []string{"choose", "tell_home", "temperament"} {
		called := false
		v := voice{turn: "u1", replyCard: &card{ID: "c", Generation: "g"}, open: &card{ID: "c", Generation: "g"}, judge: func(p map[string]any) (map[string]string, error) {
			called = true
			if p["turn"] != "u1" || p["evidence"] != "yes" || p["tool"] != name {
				t.Fatalf("bad proposal %v", p)
			}
			if name == "choose" && (p["generation"] != "g" || p["option"] != "yes") {
				t.Fatalf("bad choice %v", p)
			}
			if _, ok := p["args"].(map[string]any)["also"]; ok {
				t.Fatal("evidence metadata leaked into intent")
			}
			return map[string]string{"outcome": "clarify", "reason": "which step"}, nil
		}}
		result := v.beforeToolCall(context.Background(), agent.BeforeToolCallContext{ToolCall: ai.ToolCall{Name: name}, Args: map[string]any{"option": "yes", "evidence": "yes", "also": []string{"ingredient"}}})
		if !called || result == nil || !result.Block || v.open == nil {
			t.Fatalf("%s bypassed verdict", name)
		}
	}
}
