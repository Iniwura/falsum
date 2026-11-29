package adapterbuild

import "testing"

func TestFALSUMPhase5DPResolveClassUsesNodeJudgmentForTargets(t *testing.T) {
	for _, intent := range []string{
		"SECURITY_REVIEW",
		"SECURITY_REVIEW_GENERAL",
		"VULNERABILITY_TRIAGE",
		"VULNERABILITY_TRIAGE_GENERAL",
	} {
		got, err := ResolveClass(intent, "")
		if err != nil || got != "judgment" {
			t.Fatalf("ResolveClass(%q) = %q, %v; want judgment", intent, got, err)
		}
		if explicit, err := ResolveClass(intent, "judgment"); err != nil || explicit != "judgment" {
			t.Fatalf("ResolveClass(%q, judgment) = %q, %v; want judgment", intent, explicit, err)
		}
		if _, err := ResolveClass(intent, "hybrid"); err == nil {
			t.Fatalf("ResolveClass(%q, hybrid) unexpectedly succeeded", intent)
		}
	}
}

func TestFALSUMPhase5DPRepresentativeUnchangedResolverClasses(t *testing.T) {
	if got, err := ResolveClass("CODE_REVIEW_GENERAL", ""); err != nil || got != "judgment" {
		t.Fatalf("CODE_REVIEW_GENERAL = %q, %v; want judgment", got, err)
	}
	if got, err := ResolveClass("EVENT_OUTCOME_RESOLUTION_GENERAL", ""); err != nil || got != "hybrid" {
		t.Fatalf("EVENT_OUTCOME_RESOLUTION_GENERAL = %q, %v; want hybrid", got, err)
	}
}
