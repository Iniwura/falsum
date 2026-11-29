package adapterbuild

import "testing"

func TestFALSUMPhase5DPAllNodeJudgmentFamiliesResolveJudgment(t *testing.T) {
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
		for _, intent := range []string{family, family + "_GENERAL"} {
			got, err := ResolveClass(intent, "")
			if err != nil || got != "judgment" {
				t.Fatalf("ResolveClass(%s, empty) = %q, %v; want judgment", intent, got, err)
			}
			if got, err := ResolveClass(intent, "judgment"); err != nil || got != "judgment" {
				t.Fatalf("ResolveClass(%s, judgment) = %q, %v; want judgment", intent, got, err)
			}
			if _, err := ResolveClass(intent, "hybrid"); err == nil {
				t.Fatalf("ResolveClass(%s, hybrid) unexpectedly succeeded", intent)
			}
		}
	}
}

func TestFALSUMPhase5DPOnlyTwoNodeHybridFamiliesRemainHybrid(t *testing.T) {
	for _, family := range []string{"MALWARE_DETECTION", "THREAT_INTELLIGENCE"} {
		for _, intent := range []string{family, family + "_GENERAL"} {
			if got, err := ResolveClass(intent, ""); err != nil || got != "hybrid" {
				t.Fatalf("ResolveClass(%s, empty) = %q, %v; want hybrid", intent, got, err)
			}
			if got, err := ResolveClass(intent, "hybrid"); err != nil || got != "hybrid" {
				t.Fatalf("ResolveClass(%s, hybrid) = %q, %v; want hybrid", intent, got, err)
			}
			if _, err := ResolveClass(intent, "judgment"); err == nil {
				t.Fatalf("ResolveClass(%s, judgment) unexpectedly succeeded", intent)
			}
		}
	}
}
