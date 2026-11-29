package catalog

import "testing"

func TestFALSUMPhase5DPNodeAlignedTargetFamilies(t *testing.T) {
	if got := len(judgmentOrHybrid); got != 31 {
		t.Fatalf("adapter whitelist size = %d, want 31", got)
	}
	if got := len(compiledHybrid); got != 18 {
		t.Fatalf("compiled hybrid size = %d, want 18 after the target patch", got)
	}
	for _, family := range []string{"SECURITY_REVIEW", "VULNERABILITY_TRIAGE"} {
		if _, ok := judgmentOrHybrid[family]; !ok {
			t.Fatalf("%s unexpectedly left the adapter whitelist", family)
		}
		if _, ok := compiledHybrid[family]; ok {
			t.Fatalf("%s still appears in compiledHybrid", family)
		}
		got, ok := CompiledClassOf(family)
		if !ok || got != ClassJudgment {
			t.Fatalf("CompiledClassOf(%s) = %q, %v; want judgment, true", family, got, ok)
		}
	}
}

func TestFALSUMPhase5DPRepresentativeUnchangedClasses(t *testing.T) {
	if got, ok := CompiledClassOf("CODE_REVIEW"); !ok || got != ClassJudgment {
		t.Fatalf("CODE_REVIEW = %q, %v; want judgment, true", got, ok)
	}
	if got, ok := CompiledClassOf("EVENT_OUTCOME_RESOLUTION"); !ok || got != ClassHybrid {
		t.Fatalf("EVENT_OUTCOME_RESOLUTION = %q, %v; want hybrid, true", got, ok)
	}
}
