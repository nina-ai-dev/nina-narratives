package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"testing"

	"github.com/gorilla/websocket"
)

// Home Assistant's registries, as its websocket lists them: the apartment Nina discovers (sitl/real/home5).
func TestTheRegistriesAreListedAsHomeAssistantDoes(t *testing.T) {
	b, err := os.ReadFile("../real/home5/apartment.json")
	if err != nil {
		t.Fatal(err)
	}
	var ap struct {
		Registry map[string][]any `json:"registry"`
	}
	if err := json.Unmarshal(b, &ap); err != nil {
		t.Fatal(err)
	}
	s := &server{token: "t", states: map[string]*state{}, subs: map[*websocket.Conn]*sync.Mutex{}, registry: ap.Registry}
	hs := httptest.NewServer(http.HandlerFunc(s.ws))
	defer hs.Close()
	c, _, err := websocket.DefaultDialer.Dial("ws"+strings.TrimPrefix(hs.URL, "http"), nil)
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	var m map[string]any
	c.ReadJSON(&m)
	c.WriteJSON(map[string]any{"type": "auth", "access_token": "t"})
	c.ReadJSON(&m)
	want := map[string]int{"floor": 1, "area": 8, "device": 25, "entity": 46}
	for i, name := range []string{"floor", "area", "device", "entity"} {
		c.WriteJSON(map[string]any{"id": i + 1, "type": "config/" + name + "_registry/list"})
		var r struct {
			ID      int              `json:"id"`
			Success bool             `json:"success"`
			Result  []map[string]any `json:"result"`
		}
		if err := c.ReadJSON(&r); err != nil || !r.Success || r.ID != i+1 || len(r.Result) != want[name] {
			t.Fatalf("%s: %v %+v", name, err, r)
		}
	}
}
