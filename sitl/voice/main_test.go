package main

import (
	"context"
	"testing"

	"github.com/sky-valley/pi/agent"
	"github.com/sky-valley/pi/ai"
)

func TestHomeCardRequiresPersonStartedRun(t *testing.T) {
	v := &voice{cards: []agent.AgentTool{{Name: "temperament"}}}
	call := agent.BeforeToolCallContext{ToolCall: ai.ToolCall{Name: "temperament"}}
	if result := v.beforeToolCall(context.Background(), call); result == nil || !result.Block {
		t.Fatal("home card permitted in a home-started run")
	}
	if len(v.block) != 1 || v.block[0] != "temperament" {
		t.Fatalf("blocked calls = %v", v.block)
	}
	v.fromPerson = true
	if result := v.beforeToolCall(context.Background(), call); result != nil {
		t.Fatal("home card was blocked in a person-started run")
	}
}

func TestHomeCardGuardKeepsConversationTools(t *testing.T) {
	v := &voice{open: &card{ID: "offer", Options: []option{{ID: "airing"}}}}
	ctx := context.Background()
	tell := agent.BeforeToolCallContext{ToolCall: ai.ToolCall{Name: "tell_home"}}
	if v.beforeToolCall(ctx, tell) != nil {
		t.Fatal("tell_home was blocked by the home card guard")
	}
	choose := agent.BeforeToolCallContext{
		ToolCall: ai.ToolCall{Name: "choose"},
		Args:     map[string]any{"option": "airing"},
	}
	if result := v.beforeToolCall(ctx, choose); result == nil || !result.Block {
		t.Fatal("choose was permitted without a reply")
	}
	v.fromPerson, v.replyCard = true, "offer"
	if v.beforeToolCall(ctx, choose) != nil {
		t.Fatal("valid reply was blocked")
	}
}
