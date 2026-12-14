// EXPERIMENT (evaluation/loop/member): the member bound to the runtime's choice port.
//
// The member's composition (domains/: her composed ontology, the fixture's lasting way, the lemmas, the imagined
// person) runs under metis-runtime's home service. Its state is kept: every atom is given as a question whose
// conclusions all stay (Keep: everything), where her director today takes them away again. The person's answer is
// the port's: bound, the imagined person's two clauses are masked, the question is a card with two options, and the
// answer comes back as one reading (chosen(..) for yes, declined(..) for no: metis-runtime 0ff8723).
//
//	METISC=<metis-lang>/src/metisc go test ./...      (cgo: libmetis_rt, as metis-runtime's own tests)
package port

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"testing"

	"github.com/metis-lang-dev/metis-runtime/pkg/metishome"
)

var (
	asksAtom  = regexp.MustCompile(`^asks\((\w+),(\w+)\)$`)
	waitsAtom = regexp.MustCompile(`^waits_on\((\w+),(\w+),(\w+)\)$`)
	levelAtom = regexp.MustCompile(`^level_is\((\w+),here,(\w+)\)$`)
)

// rig is the member with its last settled counts (the port's projection is given them at every beat).
type rig struct {
	s      *metishome.Service
	counts map[string]int
}

func all(string) bool { return true }

var built sync.Once

// build compiles the composition anew, once a run: the image under domains/build/ is never one of an earlier program.
func build(t *testing.T, metisc, root string) {
	t.Helper()
	built.Do(func() {
		domains := filepath.Join(root, "domains")
		if err := os.RemoveAll(filepath.Join(domains, "build")); err != nil {
			t.Fatal(err)
		}
		cmd := exec.Command(metisc, "build", ".")
		cmd.Dir = domains
		cmd.Env = append(os.Environ(), "METIS_HOME="+filepath.Join(root, "..", "..", "..", ".."))
		if out, err := cmd.CombinedOutput(); err != nil {
			t.Fatalf("build the member's composition: %v\n%s", err, out)
		}
	})
}

// open starts the member with that seed; bound: with the choice port's hooks.
func open(t *testing.T, seed uint64, bound bool) (*rig, error) {
	t.Helper()
	metisc := os.Getenv("METISC")
	if metisc == "" {
		t.Skip("set METISC to the compiler")
	}
	root, err := os.Getwd()
	if err != nil {
		t.Fatal(err)
	}
	build(t, metisc, root)
	r := &rig{counts: map[string]int{}}
	o := metishome.Options{Root: root, Metisc: metisc, Composed: true, Packages: []string{"director"},
		Session: "member-port", Records: "off", Seed: seed}
	if bound {
		// what her host would do: a question that stands is a card for the owner, with a yes and a no. The yes is her
		// offer unit's reading: the deed with the reading it is for, read from the tie (waits_on) and the level.
		o.Choices = &metishome.ChoiceHooks{Offers: func(v metishome.ChoiceView) (offers []metishome.ChoiceOffer) {
			r.counts = v.Counts
			for atom, n := range v.Counts {
				m := asksAtom.FindStringSubmatch(atom)
				if n == 0 || m == nil {
					continue
				}
				deed, class := m[1], m[2]
				for w, n := range v.Counts {
					wm := waitsAtom.FindStringSubmatch(w)
					if n == 0 || wm == nil || wm[2] != deed || wm[3] != class {
						continue
					}
					for l, n := range v.Counts {
						lm := levelAtom.FindStringSubmatch(l)
						if n == 0 || lm == nil || lm[1] != wm[1] {
							continue
						}
						offers = append(offers, metishome.ChoiceOffer{
							ID: deed + " " + class, Addressees: []string{"owner"}, Premises: []string{l},
							Options: []metishome.ChoiceOption{
								{ID: "yes", Meaning: "Yes: " + deed + " the " + class, Reading: fmt.Sprintf("chosen(%s,%s,%s,%s)", deed, class, lm[1], lm[2])},
								{ID: "no", Meaning: "No: leave the " + class, Reading: fmt.Sprintf("declined(%s,%s)", deed, class)},
							}})
					}
				}
			}
			return offers
		}}
	}
	s, err := metishome.Open(o)
	if err != nil {
		return nil, err
	}
	r.s = s
	return r, nil
}

// tell gives the member atoms and a beat; nothing is taken away again.
func (r *rig) tell(t *testing.T, atoms ...string) {
	t.Helper()
	if _, err := r.s.Question(all, all, atoms...); err != nil {
		t.Fatalf("tell %v: %v", atoms, err)
	}
	r.s.Beat()
}

func (r *rig) has(atom string) bool { return r.counts[atom] > 0 }

func (r *rig) state(prefixes ...string) string {
	var out []string
	for atom, n := range r.counts {
		for _, p := range prefixes {
			if n > 0 && strings.HasPrefix(atom, p) {
				out = append(out, atom)
			}
		}
	}
	return strings.Join(out, " ")
}

// asked runs the member to the question: it is noisy, the washing is on, the person wants it right. Her remedy rules
// draw one easing deed a look (pausing it, which is hers to do, or the fixture's ending it, which would last): the
// seeds are tried until the lasting one is drawn and asked.
func asked(t *testing.T) (*rig, metishome.ChoiceCard) {
	t.Helper()
	for seed := uint64(1); seed <= 16; seed++ {
		r, err := open(t, seed, true)
		if err != nil {
			t.Fatal(err)
		}
		r.tell(t, "level_is(noise,here,high)", "at(washing,here)", "wish(noise)")
		r.s.Beat()
		if cards := r.s.ChoiceCards(); len(cards) == 1 {
			t.Logf("seed %d: asked; %s", seed, r.state("asks(", "waits_on(", "doing(", "pursuing("))
			return r, cards[0]
		}
	}
	t.Fatal("no seed of 16 drew the lasting way: no question was asked")
	return nil, metishome.ChoiceCard{}
}

// CONTROL: unbound, the composition does not start: a home that cannot ask must not draw a person's yes.
func TestUnboundTheMemberDoesNotStart(t *testing.T) {
	if _, err := open(t, 1, false); err == nil || !strings.Contains(err.Error(), "needs a choice binding") {
		t.Fatalf("unbound: %v", err)
	}
}

// Bound, the question is a card and nothing is drawn: the deed does not go out, the member keeps its state, and a
// further beat changes nothing. Yes is one reading: the deed goes out, tied to its wish.
func TestTheirYesIsThePortsReading(t *testing.T) {
	r, card := asked(t)
	if len(card.Options) != 2 || !r.has("asks(end,washing)") || r.has("doing(end,washing)") || r.has("refusal(end,washing)") {
		t.Fatalf("the question: %+v; %s", card, r.state("asks(", "doing(", "refusal("))
	}
	r.s.Beat()
	r.s.Beat()
	if !r.has("asks(end,washing)") || r.has("doing(end,washing)") || !r.has("pursuing(wish,noise,fair)") || len(r.s.ChoiceCards()) != 1 {
		t.Fatalf("waiting: the imagined person answered, or the state went: %s", r.state("asks(", "doing(", "pursuing("))
	}
	if err := r.s.Choose(metishome.ChoiceAnswer{Card: card.ID, Generation: card.Generation, Option: "yes", Speaker: "guest"}); err == nil {
		t.Fatal("CONTROL: a guest answered the owner's card")
	}
	if err := r.s.Choose(metishome.ChoiceAnswer{Card: card.ID, Generation: card.Generation, Option: "yes", Speaker: "owner"}); err != nil {
		t.Fatal(err)
	}
	r.s.Beat()
	r.s.Beat()
	if !r.has("doing(end,washing)") || r.has("asks(end,washing)") || !r.has("waits_on(noise,end,washing)") || len(r.s.ChoiceCards()) != 0 {
		t.Fatalf("after yes: %s", r.state("asks(", "doing(", "waits_on(", "closed("))
	}
}

// No is one reading too: the way is closed for the wish as refused and nothing goes out. Her rules look again; her
// remedy rules pool one easing deed a look, here the refused one again, so no way is left and the stop is said.
func TestTheirNoIsThePortsReading(t *testing.T) {
	r, card := asked(t)
	if err := r.s.Choose(metishome.ChoiceAnswer{Card: card.ID, Generation: card.Generation, Option: "no", Speaker: "owner"}); err != nil {
		t.Fatal(err)
	}
	r.s.Beat()
	r.s.Beat()
	if !r.has("closed(end,washing,noise,refused)") || r.has("doing(end,washing)") || r.has("asks(end,washing)") || len(r.s.ChoiceCards()) != 0 {
		t.Fatalf("after no: %s", r.state("asks(", "doing(", "closed(", "given_up(", "pursuing("))
	}
	if !r.has("given_up(wish,noise,fair,stuck)") || r.has("pursuing(wish,noise,fair)") || r.has("budget(wish,noise,fair,eight)") {
		t.Fatalf("no other way was pooled, and the wish is not over: %s", r.state("given_up(", "pursuing(", "budget("))
	}
	t.Logf("after no: %s", r.state("closed(", "doing(", "given_up(", "pursuing("))
}
