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

func TestFlashFallbackUsesOneAssistantResult(t *testing.T) {
	flash := &ai.Model{ID: "gemini-3.5-flash"}
	lite := &ai.Model{ID: fallbackID}
	for _, test := range []struct {
		name      string
		primary   *ai.AssistantMessage
		wantModel string
	}{
		{"provider error", &ai.AssistantMessage{StopReason: ai.StopError}, lite.ID},
		{"empty speech", &ai.AssistantMessage{StopReason: ai.StopStop}, lite.ID},
		{"tool call", &ai.AssistantMessage{StopReason: ai.StopToolUse, Content: ai.ContentList{ai.ToolCall{Name: "choose"}}}, flash.ID},
	} {
		t.Run(test.name, func(t *testing.T) {
			test.primary.Model = flash.ID
			stream := flashWithFallback(lite, func(_ context.Context, model *ai.Model, _ ai.Context, _ *ai.SimpleStreamOptions) *ai.AssistantMessage {
				if model == flash {
					return test.primary
				}
				return &ai.AssistantMessage{
					Model: model.ID, StopReason: ai.StopStop, Content: ai.ContentList{ai.TextContent{Text: "I heard you."}},
				}
			})
			result := stream(context.Background(), flash, ai.TranscriptContext{}, nil).Result()
			if result.Model != test.wantModel {
				t.Fatalf("got %q, want %q", result.Model, test.wantModel)
			}
		})
	}
}

func TestGoogleToolContinuationKeepsItsModel(t *testing.T) {
	flash := &ai.Model{ID: googleFlash}
	lite := &ai.Model{ID: fallbackID}
	for _, origin := range []*ai.Model{flash, lite} {
		var tried []*ai.Model
		stream := flashWithFallback(lite, func(_ context.Context, model *ai.Model, _ ai.Context, _ *ai.SimpleStreamOptions) *ai.AssistantMessage {
			tried = append(tried, model)
			return &ai.AssistantMessage{Model: model.ID, StopReason: ai.StopError}
		})
		transcript := ai.TranscriptContext{Messages: []ai.Message{ai.AssistantMessage{Model: origin.ID}, ai.ToolResultMessage{}}}
		stream(context.Background(), flash, transcript, nil).Result()
		if len(tried) != 1 || tried[0] != origin {
			t.Fatalf("tool continuation of %s did not stay on its model", origin.ID)
		}
	}
}

// With her release's setup, her card tools (home_*) go to the dialogue gate under the member's name, their Acts fields
// kept out of the intent; her other tools never reach the gate and are answered as not simulated (CONTROL: without a
// setup, the SITL's own tools are declared).
func TestHerReleaseSetupsToolsAreHers(t *testing.T) {
	s := &herSetup{System: "her charter"}
	for _, n := range []string{"home_timers", "keep_in_mind", "choose"} {
		s.Tools = append(s.Tools, struct {
			Name        string         `json:"name"`
			Description string         `json:"description"`
			Parameters  map[string]any `json:"parametersJsonSchema"`
		}{Name: n, Description: n, Parameters: map[string]any{"type": "object", "properties": map[string]any{}}})
	}
	var got []map[string]any
	v := &voice{setup: s, turn: "u1", judge: func(p map[string]any) (map[string]string, error) {
		got = append(got, p)
		return map[string]string{"outcome": "committed"}, nil
	}}
	names := map[string]bool{}
	for _, tl := range v.tools() {
		names[tl.Name] = true
	}
	if !names["home_timers"] || !names["keep_in_mind"] || !names["choose"] || names["tell_home"] || systemOf(s) != "her charter" {
		t.Fatalf("her tools: %v", names)
	}
	args := map[string]any{"intent": "SET", "minutes": 5, "act": "request", "said_to": "you", "evidence": "five minutes", "also": []string{}}
	if r := v.beforeToolCall(context.Background(), agent.BeforeToolCallContext{ToolCall: ai.ToolCall{Name: "home_timers"}, Args: args}); r != nil {
		t.Fatalf("committed, yet blocked: %v", r)
	}
	if len(got) != 1 || got[0]["tool"] != "timers" || got[0]["act"] != "request" {
		t.Fatalf("the proposal: %v", got)
	}
	if _, ok := got[0]["args"].(map[string]any)["act"]; ok {
		t.Fatal("Acts fields leaked into the intent")
	}
	if r := v.beforeToolCall(context.Background(), agent.BeforeToolCallContext{ToolCall: ai.ToolCall{Name: "keep_in_mind"}, Args: map[string]any{"words": "x"}}); r != nil || len(got) != 1 {
		t.Fatalf("her tool outside the SITL reached the gate: %v %v", r, got)
	}
	plain := &voice{}
	pn := map[string]bool{}
	for _, tl := range plain.tools() {
		pn[tl.Name] = true
	}
	if !pn["tell_home"] || pn["keep_in_mind"] || systemOf(nil) != system {
		t.Fatalf("CONTROL: the SITL's own tools without a setup: %v", pn)
	}
}
