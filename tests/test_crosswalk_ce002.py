"""Tests unitaires pour la séparation CE-002 dans `engine.crosswalk_adapter`.

Vérifie que :
  - `OPA_PASS` n'implique jamais à lui seul `SYSTEM_COMPLIANCE = ÉTABLI` ;
  - L'absence d'observations substantielles laisse les contrôles et le système à
    `INCONNU` même si OPA passe ;
  - CE-001 + CE-002 coopèrent sur les clauses alternatives d'un contrôle (`AC-2`) ;
  - L'échec OPA (`opa_passed=False`) n'invente pas une réfutation des preuves
    indépendantes déjà établies ;
  - Aucun statut observé ne peut être forcé sur `SYSTEM_COMPLIANCE`.
"""

from __future__ import annotations

import unittest

from engine.crosswalk_adapter import (
    OPA_CONTROLLER_NODE_ID,
    SYSTEM_COMPLIANCE_NODE_ID,
    OpaTestStatus,
    ProcessingStatus,
    build_default_crosswalk_adapter,
)
from engine.epistemic_graph import (
    ConflictPolicy,
    ConflictState,
    DerivedNodeMutationError,
    Status,
)


class TestCrosswalkCE002Decoupling(unittest.TestCase):
    """Validation de l'invariant CE-002 : Contrôleur ≠ Objet contrôlé."""

    def test_ce002_opa_pass_without_evidence_remains_unknown(self) -> None:
        adapter = build_default_crosswalk_adapter()

        report = adapter.evaluate(opa_passed=True)

        self.assertEqual(report["processing_status"], ProcessingStatus.PROCESSED.value)
        self.assertEqual(report["opa_test_status"], OpaTestStatus.PASSED.value)
        self.assertEqual(report["controller_epistemic_status"], Status.ESTABLISHED.value)

        # Invariant CE-002 : aucun raccourci binaire VALIDATED
        self.assertNotIn("integrity_status", report)
        self.assertEqual(report["epistemic_status"], Status.UNKNOWN.value)
        self.assertNotEqual(report["epistemic_status"], Status.ESTABLISHED.value)

        for control_id in ("AC-2", "SC-13", "IA-2"):
            self.assertEqual(report["controls"][control_id]["status"], Status.UNKNOWN.value)

        # Les projections normatives conservent INCONNU au lieu d'inventer PASSED
        self.assertEqual(
            report["framework_projections"]["ISO27001"]["A.9.2.1"]["epistemic_status"],
            Status.UNKNOWN.value,
        )
        self.assertEqual(
            report["framework_projections"]["SOC2"]["CC6.1"]["epistemic_status"],
            Status.UNKNOWN.value,
        )
        self.assertEqual(
            report["framework_projections"]["PCI_DSS"]["Req-8.3"]["epistemic_status"],
            Status.UNKNOWN.value,
        )

    def test_full_substantive_evidence_establishes_system_and_projections(self) -> None:
        adapter = build_default_crosswalk_adapter()

        report = adapter.evaluate(
            opa_passed=True,
            observations={
                "EVID_IAM_AUDIT": Status.ESTABLISHED,
                "EVID_CRYPTO_SCAN": Status.ESTABLISHED,
                "EVID_MFA_POLICY": Status.ESTABLISHED,
                "EVID_MFA_TELEMETRY": Status.ESTABLISHED,
            },
            provenance="audit_run_2026_01",
        )

        self.assertEqual(report["epistemic_status"], Status.ESTABLISHED.value)
        self.assertEqual(report["system_conflict_state"], ConflictState.NONE.value)
        self.assertEqual(
            report["system_active_premises"], ("AC-2", "SC-13", "IA-2")
        )

        iso_a942 = report["framework_projections"]["ISO27001"]["A.9.4.2"]
        self.assertEqual(iso_a942["epistemic_status"], Status.ESTABLISHED.value)
        self.assertEqual(
            iso_a942["active_premises"], ("EVID_MFA_POLICY", "EVID_MFA_TELEMETRY")
        )
        self.assertEqual(
            iso_a942["provenances"],
            {
                "EVID_MFA_POLICY": "audit_run_2026_01",
                "EVID_MFA_TELEMETRY": "audit_run_2026_01",
            },
        )

    def test_ce001_and_ce002_combined_alternative_clause_survives_contradiction(self) -> None:
        adapter = build_default_crosswalk_adapter()

        # État initial : toutes les preuves établies (y compris les deux clauses de AC-2)
        adapter.evaluate(
            opa_passed=True,
            observations={
                "EVID_IAM_AUDIT": Status.ESTABLISHED,
                "EVID_SOC2_ATTEST": Status.ESTABLISHED,
                "EVID_CRYPTO_SCAN": Status.ESTABLISHED,
                "EVID_MFA_POLICY": Status.ESTABLISHED,
                "EVID_MFA_TELEMETRY": Status.ESTABLISHED,
            },
            provenance="baseline",
        )

        # EVID_IAM_AUDIT devient CONTRADICTOIRE, EVID_SOC2_ATTEST reste ÉTABLI
        report = adapter.evaluate(
            opa_passed=True,
            observations={"EVID_IAM_AUDIT": Status.CONTRADICTORY},
            provenance="recheck_01",
        )

        ac2 = report["controls"]["AC-2"]
        self.assertEqual(ac2["status"], Status.ESTABLISHED.value)
        self.assertEqual(ac2["conflict_state"], ConflictState.NEUTRALIZED.value)
        self.assertEqual(ac2["active_premises"], ("EVID_SOC2_ATTEST",))
        self.assertEqual(ac2["compromised_clauses"], ("AC-2__clause_1",))
        self.assertEqual(report["epistemic_status"], Status.ESTABLISHED.value)

    def test_unneutralized_contradiction_while_opa_passes(self) -> None:
        adapter_unk = build_default_crosswalk_adapter(
            conflict_policy=ConflictPolicy.ORTHOGONAL_UNKNOWN
        )
        all_valid = {
            "EVID_IAM_AUDIT": Status.ESTABLISHED,
            "EVID_CRYPTO_SCAN": Status.ESTABLISHED,
            "EVID_MFA_POLICY": Status.ESTABLISHED,
            "EVID_MFA_TELEMETRY": Status.ESTABLISHED,
        }
        r1 = adapter_unk.evaluate(opa_passed=True, observations=all_valid)
        self.assertEqual(r1["epistemic_status"], Status.ESTABLISHED.value)

        # SC-13 n'a qu'une clause (EVID_CRYPTO_SCAN) -> baisse vers INCONNU malgré OPA=PASSED
        # En mode ORTHOGONAL_UNKNOWN, le conflit NON_NEUTRALISÉ reste localisé sur SC-13
        # et SYSTEM_COMPLIANCE redescend à INCONNU sans propager CONTRADICTOIRE.
        r2 = adapter_unk.evaluate(
            opa_passed=True,
            observations={"EVID_CRYPTO_SCAN": Status.CONTRADICTORY},
        )
        self.assertEqual(r2["opa_test_status"], OpaTestStatus.PASSED.value)
        self.assertEqual(r2["controls"]["SC-13"]["status"], Status.UNKNOWN.value)
        self.assertEqual(
            r2["controls"]["SC-13"]["conflict_state"], ConflictState.UNNEUTRALIZED.value
        )
        self.assertEqual(r2["epistemic_status"], Status.UNKNOWN.value)
        self.assertEqual(r2["system_conflict_state"], ConflictState.NONE.value)

        # En politique PROPAGATE_UNNEUTRALIZED -> la contradiction non neutralisée de SC-13
        # se propage jusqu'à SYSTEM_COMPLIANCE tant qu'aucune alternative n'existe.
        adapter_prop = build_default_crosswalk_adapter(
            conflict_policy=ConflictPolicy.PROPAGATE_UNNEUTRALIZED
        )
        adapter_prop.evaluate(opa_passed=True, observations=all_valid)
        r_prop = adapter_prop.evaluate(
            opa_passed=True,
            observations={"EVID_CRYPTO_SCAN": Status.CONTRADICTORY},
        )
        self.assertEqual(r_prop["opa_test_status"], OpaTestStatus.PASSED.value)
        self.assertEqual(
            r_prop["controls"]["SC-13"]["status"], Status.CONTRADICTORY.value
        )
        self.assertEqual(
            r_prop["controls"]["SC-13"]["conflict_state"],
            ConflictState.UNNEUTRALIZED.value,
        )
        self.assertEqual(r_prop["epistemic_status"], Status.CONTRADICTORY.value)
        self.assertEqual(
            r_prop["system_conflict_state"], ConflictState.UNNEUTRALIZED.value
        )

    def test_opa_failure_does_not_overwrite_established_evidence(self) -> None:
        adapter = build_default_crosswalk_adapter()

        report = adapter.evaluate(
            opa_passed=False,
            observations={
                "EVID_IAM_AUDIT": Status.ESTABLISHED,
                "EVID_CRYPTO_SCAN": Status.ESTABLISHED,
                "EVID_MFA_POLICY": Status.ESTABLISHED,
                "EVID_MFA_TELEMETRY": Status.ESTABLISHED,
            },
        )

        self.assertEqual(report["opa_test_status"], OpaTestStatus.FAILED.value)
        self.assertEqual(report["controller_epistemic_status"], Status.REFUTED.value)
        self.assertEqual(report["controls"]["AC-2"]["status"], Status.ESTABLISHED.value)
        self.assertEqual(report["controls"]["SC-13"]["status"], Status.ESTABLISHED.value)
        self.assertEqual(report["controls"]["IA-2"]["status"], Status.ESTABLISHED.value)
        self.assertEqual(report["epistemic_status"], Status.ESTABLISHED.value)

    def test_anti_tampering_blocks_direct_system_override_and_opa_injection(self) -> None:
        adapter = build_default_crosswalk_adapter()

        with self.assertRaises(DerivedNodeMutationError):
            adapter.graph.set_observed_status(
                SYSTEM_COMPLIANCE_NODE_ID, Status.ESTABLISHED
            )

        with self.assertRaises(ValueError):
            adapter.evaluate(
                opa_passed=True,
                observations={OPA_CONTROLLER_NODE_ID: Status.ESTABLISHED},
            )


if __name__ == "__main__":
    unittest.main()
