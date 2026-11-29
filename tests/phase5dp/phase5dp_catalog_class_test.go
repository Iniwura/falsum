package catalog

import "testing"

func TestFALSUMPhase5DPAllAdapterFamiliesMatchNodeClasses(t *testing.T) {
	if got := len(judgmentOrHybrid); got != 31 {
		t.Fatalf("adapter whitelist size = %d, want 31", got)
	}
	if got := len(compiledHybrid); got != 2 {
		t.Fatalf("compiled hybrid size = %d, want 2 after node alignment", got)
	}
	judgmentFamilies := []string{
		"B2B_IDENTITY_ENRICHMENT",
		"DOCUMENT_AUTHENTICITY",
		"EMAIL_SECURITY",
		"EVENT_OUTCOME_RESOLUTION",
		"FARE_RULE_VERIFY",
		"INVOICE_LEDGER_RECONCILE",
		"KYC_BIOMETRIC_LIVENESS",
		"LIVE_PORT_CONGESTION",
		"OPTIMAL_EXECUTION_ROUTE",
		"PRODUCT_AUTHENTICITY",
		"RETURN_POLICY_VERIFY",
		"SANCTIONS_SCREENING_MATCH",
		"SECURITY_REVIEW",
		"SHIP_RATE_ETA",
		"URL_SAFE",
		"VENDOR_VERIFY",
		"VULNERABILITY_TRIAGE",
		"WASH_TRADING_DETECTION",
	}
	for _, family := range judgmentFamilies {
		if _, ok := judgmentOrHybrid[family]; !ok {
			t.Fatalf("%s missing from adapter whitelist", family)
		}
		if _, ok := compiledHybrid[family]; ok {
			t.Fatalf("%s remains in compiledHybrid", family)
		}
		got, ok := CompiledClassOf(family)
		if !ok || got != ClassJudgment {
			t.Fatalf("CompiledClassOf(%s) = %q, %v; want judgment, true", family, got, ok)
		}
	}
	for _, family := range []string{"MALWARE_DETECTION", "THREAT_INTELLIGENCE"} {
		if _, ok := judgmentOrHybrid[family]; !ok {
			t.Fatalf("hybrid control %s missing from adapter whitelist", family)
		}
		if _, ok := compiledHybrid[family]; !ok {
			t.Fatalf("hybrid control %s missing from compiledHybrid", family)
		}
		got, ok := CompiledClassOf(family)
		if !ok || got != ClassHybrid {
			t.Fatalf("CompiledClassOf(%s) = %q, %v; want hybrid, true", family, got, ok)
		}
	}
}
