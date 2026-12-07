"""Couche d'intégration de référence Crosswalk découplée (CE-002).

PORTÉE ÉPISTÉMIQUE :
Le fichier `engine/crosswalk.py` issu de OneDrive (`Voici la livraison complète,
autonome, déterminist.txt`) n'est pas présent dans cet espace de travail. Ce module
ne prétend donc pas remplacer directement le fichier distant non inspecté ici :
il fournit l'adaptateur de référence prêt à remplacer le raccourci binaire
`passed_opa -> VALIDATED` dès que le Crosswalk réel sera intégré.

Invariant CE-002 appliqué :
  - `OPA_TEST_RUNNER` est un nœud `SOURCE` représentant uniquement la réussite ou
    l'échec technique du contrôleur OPA ;
  - Il n'est JAMAIS relié comme clause suffisante de `SYSTEM_COMPLIANCE` ni d'aucun
    contrôle substantiel (`Validation_Contrôleur ≠ Validation_Objet`) ;
  - Les statuts des contrôles et du système sont calculés exclusivement par
    `EpistemicGraph` à partir d'observations de preuves indépendantes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from .epistemic_graph import (
    ConflictPolicy,
    ConflictState,
    EpistemicGraph,
    Status,
)

OPA_CONTROLLER_NODE_ID = "OPA_TEST_RUNNER"
SYSTEM_COMPLIANCE_NODE_ID = "SYSTEM_COMPLIANCE"


class ProcessingStatus(StrEnum):
    """Statut technique d'exécution du pipeline Crosswalk (distinct de la vérité)."""

    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class OpaTestStatus(StrEnum):
    """Statut d'exécution du contrôleur OPA."""

    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_RUN = "NOT_RUN"


@dataclass(frozen=True)
class ControlSpec:
    """Spécification d'un contrôle et de ses clauses de justification indépendantes."""

    control_id: str
    clause_premises: tuple[tuple[str, ...], ...]
    framework_mappings: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.control_id:
            raise ValueError("control_id doit être non vide.")
        if not self.clause_premises:
            raise ValueError(
                f"Le contrôle '{self.control_id}' doit déclarer au moins une clause."
            )
        for premises in self.clause_premises:
            if not premises:
                raise ValueError(
                    f"Une clause du contrôle '{self.control_id}' est vide."
                )


def _aggregate_projection_status(
    statuses: Sequence[Status],
) -> Status:
    """Agrège de façon conservatrice plusieurs statuts de contrôles projetés."""
    if all(s == Status.ESTABLISHED for s in statuses):
        return Status.ESTABLISHED
    if any(s == Status.CONTRADICTORY for s in statuses):
        return Status.CONTRADICTORY
    if any(s == Status.REFUTED for s in statuses):
        return Status.REFUTED
    return Status.UNKNOWN


class CrosswalkEpistemicAdapter:
    """Adaptateur Crosswalk découplant l'exécution OPA du jugement épistémique."""

    def __init__(
        self,
        controls: Sequence[ControlSpec],
        *,
        system_clauses: Sequence[Sequence[str]] | None = None,
        conflict_policy: ConflictPolicy = ConflictPolicy.ORTHOGONAL_UNKNOWN,
    ) -> None:
        if not controls:
            raise ValueError("Au moins un contrôle doit être déclaré.")

        self.controls: tuple[ControlSpec, ...] = tuple(controls)
        self._control_ids: set[str] = {spec.control_id for spec in self.controls}
        if len(self._control_ids) != len(self.controls):
            raise ValueError("Les identifiants de contrôles doivent être uniques.")

        reserved = {OPA_CONTROLLER_NODE_ID, SYSTEM_COMPLIANCE_NODE_ID}
        if self._control_ids & reserved:
            raise ValueError(
                f"Identifiants réservés interdits comme contrôle : {sorted(self._control_ids & reserved)}"
            )

        self.graph = EpistemicGraph(conflict_policy=conflict_policy)
        # Nœud du contrôleur OPA : volontairement isolé des clauses substantielles.
        self.graph.add_source(OPA_CONTROLLER_NODE_ID)

        evidence_ids: set[str] = set()
        for spec in self.controls:
            for premises in spec.clause_premises:
                for premise_id in premises:
                    if premise_id in reserved or premise_id in self._control_ids:
                        raise ValueError(
                            f"La prémisse source '{premise_id}' entre en collision avec un nœud réservé ou un contrôle."
                        )
                    evidence_ids.add(premise_id)

        self.evidence_ids: tuple[str, ...] = tuple(sorted(evidence_ids))
        for evidence_id in self.evidence_ids:
            self.graph.add_source(evidence_id)

        for spec in self.controls:
            self.graph.add_derived(spec.control_id)
            for idx, premises in enumerate(spec.clause_premises, start=1):
                self.graph.add_clause(
                    spec.control_id,
                    premises,
                    clause_id=f"{spec.control_id}__clause_{idx}",
                )

        self.graph.add_derived(SYSTEM_COMPLIANCE_NODE_ID)
        effective_system_clauses = (
            [tuple(c) for c in system_clauses]
            if system_clauses is not None
            else [tuple(spec.control_id for spec in self.controls)]
        )
        if not effective_system_clauses:
            raise ValueError("system_clauses ne peut pas être vide.")
        for idx, premises in enumerate(effective_system_clauses, start=1):
            self.graph.add_clause(
                SYSTEM_COMPLIANCE_NODE_ID,
                premises,
                clause_id=f"{SYSTEM_COMPLIANCE_NODE_ID}__clause_{idx}",
            )

    def evaluate(
        self,
        *,
        opa_passed: bool | None,
        observations: Mapping[str, Status] | None = None,
        provenance: str = "crosswalk_run",
        reset_missing: bool = False,
    ) -> dict[str, Any]:
        """Exécute l'évaluation découplée sans jamais promouvoir OPA en vérité système."""
        if opa_passed is None:
            opa_status = OpaTestStatus.NOT_RUN
            controller_obs = Status.UNKNOWN
        elif opa_passed:
            opa_status = OpaTestStatus.PASSED
            controller_obs = Status.ESTABLISHED
        else:
            opa_status = OpaTestStatus.FAILED
            controller_obs = Status.REFUTED

        updates: dict[str, Status] = {OPA_CONTROLLER_NODE_ID: controller_obs}

        if reset_missing:
            for evidence_id in self.evidence_ids:
                updates[evidence_id] = Status.UNKNOWN

        if observations:
            for node_id, raw_status in observations.items():
                if node_id == OPA_CONTROLLER_NODE_ID:
                    raise ValueError(
                        "OPA_TEST_RUNNER ne peut pas être injecté dans les observations substantielles."
                    )
                updates[node_id] = Status(raw_status)

        self.graph.set_observed_statuses(updates, provenance=provenance)

        sys_snap = self.graph.get_snapshot(SYSTEM_COMPLIANCE_NODE_ID)
        ctrl_snapshots = {
            spec.control_id: self.graph.get_snapshot(spec.control_id)
            for spec in self.controls
        }

        controls_report: dict[str, dict[str, Any]] = {}
        for control_id, snap in ctrl_snapshots.items():
            premise_provenances = {
                pid: self.graph.get_snapshot(pid).provenance
                for pid in snap.active_premises
            }
            controls_report[control_id] = {
                "status": snap.status.value,
                "conflict_state": snap.conflict_state.value,
                "active_clauses": snap.active_clauses,
                "active_premises": snap.active_premises,
                "compromised_clauses": snap.compromised_clauses,
                "refuted_clauses": snap.refuted_clauses,
                "premise_provenances": premise_provenances,
            }

        framework_buckets: dict[str, dict[str, list[str]]] = {}
        for spec in self.controls:
            for framework, req_ids in spec.framework_mappings.items():
                fw_map = framework_buckets.setdefault(framework, {})
                for req_id in req_ids:
                    fw_map.setdefault(req_id, []).append(spec.control_id)

        framework_projections: dict[str, dict[str, dict[str, Any]]] = {}
        for framework, req_map in framework_buckets.items():
            proj: dict[str, dict[str, Any]] = {}
            for req_id, mapped_controls in req_map.items():
                mapped_snaps = [ctrl_snapshots[cid] for cid in mapped_controls]
                statuses = [s.status for s in mapped_snaps]
                agg_status = _aggregate_projection_status(statuses)
                active_premises: list[str] = []
                active_clauses: list[str] = []
                for s in mapped_snaps:
                    for cid in s.active_clauses:
                        if cid not in active_clauses:
                            active_clauses.append(cid)
                    for pid in s.active_premises:
                        if pid not in active_premises:
                            active_premises.append(pid)
                conflict_states = [s.conflict_state for s in mapped_snaps]
                if ConflictState.DIRECT in conflict_states:
                    agg_conflict = ConflictState.DIRECT
                elif ConflictState.UNNEUTRALIZED in conflict_states:
                    agg_conflict = ConflictState.UNNEUTRALIZED
                elif ConflictState.NEUTRALIZED in conflict_states:
                    agg_conflict = ConflictState.NEUTRALIZED
                else:
                    agg_conflict = ConflictState.NONE
                proj[req_id] = {
                    "source_controls": tuple(mapped_controls),
                    "epistemic_status": agg_status.value,
                    "conflict_state": agg_conflict.value,
                    "active_clauses": tuple(active_clauses),
                    "active_premises": tuple(active_premises),
                    "provenances": {
                        pid: self.graph.get_snapshot(pid).provenance
                        for pid in active_premises
                    },
                }
            framework_projections[framework] = proj

        return {
            "processing_status": ProcessingStatus.PROCESSED.value,
            "opa_test_status": opa_status.value,
            "controller_epistemic_status": self.graph.get_status(
                OPA_CONTROLLER_NODE_ID
            ).value,
            "epistemic_status": sys_snap.status.value,
            "system_conflict_state": sys_snap.conflict_state.value,
            "system_active_clauses": sys_snap.active_clauses,
            "system_active_premises": sys_snap.active_premises,
            "controls": controls_report,
            "framework_projections": framework_projections,
        }


def build_default_crosswalk_adapter(
    conflict_policy: ConflictPolicy = ConflictPolicy.ORTHOGONAL_UNKNOWN,
) -> CrosswalkEpistemicAdapter:
    """Construit l'adaptateur de référence pour les contrôles AC-2, SC-13 et IA-2."""
    specs = (
        ControlSpec(
            control_id="AC-2",
            clause_premises=(
                ("EVID_IAM_AUDIT",),
                ("EVID_SOC2_ATTEST",),
            ),
            framework_mappings={
                "ISO27001": ("A.9.2.1", "A.9.2.2"),
                "SOC2": ("CC6.2",),
                "PCI_DSS": ("Req-7.1",),
            },
        ),
        ControlSpec(
            control_id="SC-13",
            clause_premises=(("EVID_CRYPTO_SCAN",),),
            framework_mappings={
                "ISO27001": ("A.10.1.1",),
                "SOC2": ("CC6.1",),
                "PCI_DSS": ("Req-3.5",),
            },
        ),
        ControlSpec(
            control_id="IA-2",
            clause_premises=(("EVID_MFA_POLICY", "EVID_MFA_TELEMETRY"),),
            framework_mappings={
                "ISO27001": ("A.9.4.2",),
                "SOC2": ("CC6.1-MFA",),
                "PCI_DSS": ("Req-8.3",),
            },
        ),
    )
    return CrosswalkEpistemicAdapter(specs, conflict_policy=conflict_policy)
