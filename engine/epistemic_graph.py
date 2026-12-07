"""Moteur épistémique fondé sur un B-hypergraphe de clauses de justification.

Ce module implémente les invariants identifiés lors de la formalisation des
contre-exemples CE-001 et CE-002 :
  - Séparation stricte entre observations sources (`SOURCE`) et conclusions
    dérivées (`DERIVED`) calculées par clauses de justification ;
  - Distinction entre quatre statuts épistémiques (`ÉTABLI`, `RÉFUTÉ`,
    `INCONNU`, `CONTRADICTOIRE`) sans jamais confondre `CONTRADICTOIRE` et
    `RÉFUTÉ` ;
  - Clauses conjonctives de support et de réfutation permettant de représenter
    des formes normales disjonctives telles que `(A ∧ B) ∨ C` ;
  - Propagation d'incidence sur le cône descendant `D(triggers)` en ordre
    topologique déterministe (chaque nœud diamant est recalculé une seule fois)
    et recalcul pur depuis l'état courant des prémisses (sans mémoire résiduelle).
"""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    """Statut épistémique à quatre valeurs d'un nœud du graphe."""

    ESTABLISHED = "ÉTABLI"
    REFUTED = "RÉFUTÉ"
    UNKNOWN = "INCONNU"
    CONTRADICTORY = "CONTRADICTOIRE"


class NodeKind(StrEnum):
    """Nature épistémique d'un nœud : source observée ou conclusion dérivée."""

    SOURCE = "SOURCE"
    DERIVED = "DERIVED"


class ClausePolarity(StrEnum):
    """Polarité d'une clause vis-à-vis du nœud cible."""

    SUPPORT = "SUPPORT"
    REFUTATION = "REFUTATION"


class ClauseStatus(StrEnum):
    """État d'évaluation d'une clause conjonctive à partir de ses prémisses."""

    SATISFIED = "SATISFAITE"
    REFUTED = "RÉFUTÉE"
    CONTRADICTORY = "CONTRADICTOIRE"
    UNKNOWN = "INCONNUE"


class ConflictState(StrEnum):
    """Qualification d'un conflit sur un nœud du graphe."""

    NONE = "AUCUN"
    NEUTRALIZED = "NEUTRALISÉ"
    UNNEUTRALIZED = "NON_NEUTRALISÉ"
    DIRECT = "DIRECT"


class ConflictPolicy(StrEnum):
    """Politique d'agrégation lorsqu'aucun chemin de support n'est établi ni inconnu
    et qu'au moins une clause de support est frappée par une contradiction amont.
    """

    ORTHOGONAL_UNKNOWN = "ORTHOGONAL_UNKNOWN"
    PROPAGATE_UNNEUTRALIZED = "PROPAGATE_UNNEUTRALIZED"


class EpistemicGraphError(Exception):
    """Erreur de base du moteur épistémique."""


class UnknownNodeError(EpistemicGraphError):
    """Nœud inexistant dans le graphe."""


class DuplicateNodeError(EpistemicGraphError):
    """Tentative d'enregistrement d'un identifiant de nœud déjà présent."""


class DerivedNodeMutationError(EpistemicGraphError):
    """Tentative d'imposition directe d'un statut observé sur un nœud dérivé."""


class SourceNodeClauseError(EpistemicGraphError):
    """Tentative d'attachement d'une clause de justification à un nœud source."""


class CycleError(EpistemicGraphError):
    """L'ajout de la clause introduirait un cycle dans le graphe de dépendances."""


class DuplicateClauseError(EpistemicGraphError):
    """Tentative d'enregistrement d'un identifiant de clause déjà présent."""


class UnknownClauseError(EpistemicGraphError):
    """Identifiant de clause inexistant."""


@dataclass(frozen=True)
class JustificationClause:
    """Clause conjonctive liant des prémisses à un nœud cible dérivé."""

    clause_id: str
    target_id: str
    premises: tuple[str, ...]
    polarity: ClausePolarity = ClausePolarity.SUPPORT
    description: str = ""


@dataclass(frozen=True)
class ClauseEvaluation:
    """Résultat détaillé de l'évaluation courante d'une clause."""

    clause_id: str
    polarity: ClausePolarity
    premises: tuple[str, ...]
    status: ClauseStatus
    established_premises: tuple[str, ...]
    refuted_premises: tuple[str, ...]
    contradictory_premises: tuple[str, ...]
    unknown_premises: tuple[str, ...]


@dataclass(frozen=True)
class NodeSnapshot:
    """Instantané immuable de l'état épistémique et de la provenance d'un nœud."""

    node_id: str
    kind: NodeKind
    status: Status
    conflict_state: ConflictState
    provenance: str | None
    active_clauses: tuple[str, ...]
    active_premises: tuple[str, ...]
    active_refutation_clauses: tuple[str, ...]
    compromised_clauses: tuple[str, ...]
    refuted_clauses: tuple[str, ...]
    clause_evaluations: tuple[ClauseEvaluation, ...]


@dataclass(frozen=True)
class IncidenceReport:
    """Compte-rendu d'une propagation d'incidence et du recalcul topologique."""

    triggers: tuple[str, ...]
    visited_nodes: tuple[str, ...]
    changed_nodes: tuple[str, ...]
    recalculation_counts: dict[str, int]


@dataclass
class _NodeState:
    """État interne mutable d'un nœud (jamais exposé tel quel)."""

    node_id: str
    kind: NodeKind
    status: Status = Status.UNKNOWN
    conflict_state: ConflictState = ConflictState.NONE
    provenance: str | None = None
    active_clauses: tuple[str, ...] = ()
    active_premises: tuple[str, ...] = ()
    active_refutation_clauses: tuple[str, ...] = ()
    compromised_clauses: tuple[str, ...] = ()
    refuted_clauses: tuple[str, ...] = ()
    clause_evaluations: tuple[ClauseEvaluation, ...] = ()

    def signature(
        self,
    ) -> tuple[
        Status,
        ConflictState,
        tuple[str, ...],
        tuple[str, ...],
        tuple[str, ...],
        tuple[str, ...],
    ]:
        return (
            self.status,
            self.conflict_state,
            self.active_clauses,
            self.active_refutation_clauses,
            self.compromised_clauses,
            self.refuted_clauses,
        )

    def to_snapshot(self) -> NodeSnapshot:
        return NodeSnapshot(
            node_id=self.node_id,
            kind=self.kind,
            status=self.status,
            conflict_state=self.conflict_state,
            provenance=self.provenance,
            active_clauses=self.active_clauses,
            active_premises=self.active_premises,
            active_refutation_clauses=self.active_refutation_clauses,
            compromised_clauses=self.compromised_clauses,
            refuted_clauses=self.refuted_clauses,
            clause_evaluations=self.clause_evaluations,
        )


def _evaluate_clause(
    clause: JustificationClause,
    statuses: Mapping[str, Status],
) -> ClauseEvaluation:
    """Évalue purement une clause à partir des statuts courants de ses prémisses."""
    established: list[str] = []
    refuted: list[str] = []
    contradictory: list[str] = []
    unknown: list[str] = []

    for premise_id in clause.premises:
        premise_status = statuses[premise_id]
        if premise_status == Status.ESTABLISHED:
            established.append(premise_id)
        elif premise_status == Status.REFUTED:
            refuted.append(premise_id)
        elif premise_status == Status.CONTRADICTORY:
            contradictory.append(premise_id)
        else:
            unknown.append(premise_id)

    if len(established) == len(clause.premises):
        clause_status = ClauseStatus.SATISFIED
    elif refuted:
        clause_status = ClauseStatus.REFUTED
    elif contradictory:
        clause_status = ClauseStatus.CONTRADICTORY
    else:
        clause_status = ClauseStatus.UNKNOWN

    return ClauseEvaluation(
        clause_id=clause.clause_id,
        polarity=clause.polarity,
        premises=clause.premises,
        status=clause_status,
        established_premises=tuple(established),
        refuted_premises=tuple(refuted),
        contradictory_premises=tuple(contradictory),
        unknown_premises=tuple(unknown),
    )


def _unique_ordered_premises(evals: Sequence[ClauseEvaluation]) -> tuple[str, ...]:
    """Retourne les prémisses uniques des clauses satisfaites en préservant l'ordre."""
    seen: set[str] = set()
    ordered: list[str] = []
    for evaluation in evals:
        for premise_id in evaluation.premises:
            if premise_id not in seen:
                seen.add(premise_id)
                ordered.append(premise_id)
    return tuple(ordered)


class EpistemicGraph:
    """Graphe épistémique orienté acyclique à clauses de justification (B-hypergraphe)."""

    def __init__(
        self,
        conflict_policy: ConflictPolicy = ConflictPolicy.ORTHOGONAL_UNKNOWN,
    ) -> None:
        self.conflict_policy = ConflictPolicy(conflict_policy)
        self._nodes: dict[str, _NodeState] = {}
        self._clauses: dict[str, JustificationClause] = {}
        self._node_clauses: dict[str, list[str]] = {}
        # Multiplicité des arêtes (prémisse -> enfant -> nombre de clauses)
        self._child_edge_counts: dict[str, dict[str, int]] = {}
        self._parent_edge_counts: dict[str, dict[str, int]] = {}
        self._clause_counter: int = 0

    def add_source(
        self,
        node_id: str,
        initial_status: Status = Status.UNKNOWN,
        provenance: str | None = None,
    ) -> NodeSnapshot:
        """Enregistre un nœud source (observation externe admissible)."""
        if not node_id or not isinstance(node_id, str):
            raise ValueError("node_id doit être une chaîne non vide.")
        if node_id in self._nodes:
            raise DuplicateNodeError(f"Le nœud '{node_id}' existe déjà.")

        status = Status(initial_status)
        conflict_state = (
            ConflictState.DIRECT if status == Status.CONTRADICTORY else ConflictState.NONE
        )
        state = _NodeState(
            node_id=node_id,
            kind=NodeKind.SOURCE,
            status=status,
            conflict_state=conflict_state,
            provenance=provenance,
        )
        self._nodes[node_id] = state
        self._child_edge_counts[node_id] = {}
        self._parent_edge_counts[node_id] = {}
        return state.to_snapshot()

    def add_derived(self, node_id: str) -> NodeSnapshot:
        """Enregistre un nœud dérivé (né INCONNU, calculé uniquement par ses clauses)."""
        if not node_id or not isinstance(node_id, str):
            raise ValueError("node_id doit être une chaîne non vide.")
        if node_id in self._nodes:
            raise DuplicateNodeError(f"Le nœud '{node_id}' existe déjà.")

        state = _NodeState(
            node_id=node_id,
            kind=NodeKind.DERIVED,
            status=Status.UNKNOWN,
            conflict_state=ConflictState.NONE,
        )
        self._nodes[node_id] = state
        self._node_clauses[node_id] = []
        self._child_edge_counts[node_id] = {}
        self._parent_edge_counts[node_id] = {}
        return state.to_snapshot()

    def add_clause(
        self,
        target_id: str,
        premises: Sequence[str],
        *,
        clause_id: str | None = None,
        description: str = "",
    ) -> JustificationClause:
        """Ajoute une clause conjonctive de support `premises => target_id`."""
        return self._add_clause_with_polarity(
            target_id=target_id,
            premises=premises,
            polarity=ClausePolarity.SUPPORT,
            clause_id=clause_id,
            description=description,
        )

    def add_refutation_clause(
        self,
        target_id: str,
        premises: Sequence[str],
        *,
        clause_id: str | None = None,
        description: str = "",
    ) -> JustificationClause:
        """Ajoute une clause conjonctive de réfutation `premises => ¬target_id`."""
        return self._add_clause_with_polarity(
            target_id=target_id,
            premises=premises,
            polarity=ClausePolarity.REFUTATION,
            clause_id=clause_id,
            description=description,
        )

    def _add_clause_with_polarity(
        self,
        *,
        target_id: str,
        premises: Sequence[str],
        polarity: ClausePolarity,
        clause_id: str | None,
        description: str,
    ) -> JustificationClause:
        target = self._require_node(target_id)
        if target.kind != NodeKind.DERIVED:
            raise SourceNodeClauseError(
                f"Impossible d'attacher une clause au nœud SOURCE '{target_id}'."
            )

        premise_tuple = tuple(premises)
        if not premise_tuple:
            raise ValueError("Une clause doit contenir au moins une prémisse.")
        if len(set(premise_tuple)) != len(premise_tuple):
            raise ValueError(
                f"La clause pour '{target_id}' contient des prémisses en double."
            )

        for premise_id in premise_tuple:
            self._require_node(premise_id)
            if premise_id == target_id:
                raise CycleError(
                    f"Auto-boucle interdite sur le nœud '{target_id}'."
                )

        if self._any_reachable(start=target_id, targets=set(premise_tuple)):
            raise CycleError(
                f"L'ajout de la clause vers '{target_id}' créerait un cycle."
            )

        if clause_id is None:
            cid = self._next_clause_id(target_id, polarity)
        else:
            if not clause_id or not isinstance(clause_id, str):
                raise ValueError("clause_id doit être une chaîne non vide.")
            if clause_id in self._clauses:
                raise DuplicateClauseError(
                    f"L'identifiant de clause '{clause_id}' existe déjà."
                )
            cid = clause_id

        clause = JustificationClause(
            clause_id=cid,
            target_id=target_id,
            premises=premise_tuple,
            polarity=polarity,
            description=description,
        )
        self._clauses[cid] = clause
        self._node_clauses[target_id].append(cid)

        for premise_id in premise_tuple:
            self._child_edge_counts[premise_id][target_id] = (
                self._child_edge_counts[premise_id].get(target_id, 0) + 1
            )
            self._parent_edge_counts[target_id][premise_id] = (
                self._parent_edge_counts[target_id].get(premise_id, 0) + 1
            )

        self.recalculate(triggers=(target_id,))
        return clause

    def remove_clause(self, clause_id: str) -> IncidenceReport:
        """Supprime une clause et recalcule le nœud cible ainsi que son cône descendant."""
        clause = self._clauses.get(clause_id)
        if clause is None:
            raise UnknownClauseError(f"Clause inconnue : '{clause_id}'.")

        del self._clauses[clause_id]
        self._node_clauses[clause.target_id].remove(clause_id)

        for premise_id in clause.premises:
            child_map = self._child_edge_counts[premise_id]
            remaining = child_map[clause.target_id] - 1
            if remaining <= 0:
                del child_map[clause.target_id]
            else:
                child_map[clause.target_id] = remaining

            parent_map = self._parent_edge_counts[clause.target_id]
            remaining_p = parent_map[premise_id] - 1
            if remaining_p <= 0:
                del parent_map[premise_id]
            else:
                parent_map[premise_id] = remaining_p

        return self.recalculate(triggers=(clause.target_id,))

    def set_observed_status(
        self,
        node_id: str,
        status: Status,
        *,
        provenance: str | None = None,
    ) -> IncidenceReport:
        """Met à jour un nœud source observé et déclenche la propagation d'incidence."""
        return self.set_observed_statuses({node_id: status}, provenance=provenance)

    def set_observed_statuses(
        self,
        updates: Mapping[str, Status],
        *,
        provenance: str | None = None,
    ) -> IncidenceReport:
        """Met à jour atomiquement un lot de nœuds sources puis propage une seule fois."""
        if not updates:
            return IncidenceReport(
                triggers=(),
                visited_nodes=(),
                changed_nodes=(),
                recalculation_counts={},
            )

        validated: list[tuple[_NodeState, Status]] = []
        for node_id, raw_status in updates.items():
            node = self._require_node(node_id)
            if node.kind != NodeKind.SOURCE:
                raise DerivedNodeMutationError(
                    f"Impossible d'imposer un statut observé sur le nœud DERIVED '{node_id}'."
                )
            validated.append((node, Status(raw_status)))

        for node, status in validated:
            node.status = status
            node.conflict_state = (
                ConflictState.DIRECT
                if status == Status.CONTRADICTORY
                else ConflictState.NONE
            )
            if provenance is not None:
                node.provenance = provenance

        triggers = tuple(updates.keys())
        return self.recalculate(triggers=triggers)

    def recalculate(
        self,
        triggers: Sequence[str] | None = None,
    ) -> IncidenceReport:
        """Recalcule les nœuds dérivés touchés en ordre topologique déterministe."""
        if triggers is None:
            trigger_tuple: tuple[str, ...] = ()
            target_set = {
                node_id
                for node_id, state in self._nodes.items()
                if state.kind == NodeKind.DERIVED
            }
        else:
            trigger_tuple = tuple(triggers)
            for node_id in trigger_tuple:
                self._require_node(node_id)
            target_set = set(self._collect_descendants(trigger_tuple))
            for node_id in trigger_tuple:
                if self._nodes[node_id].kind == NodeKind.DERIVED:
                    target_set.add(node_id)

        if not target_set:
            return IncidenceReport(
                triggers=trigger_tuple,
                visited_nodes=(),
                changed_nodes=(),
                recalculation_counts={},
            )

        ordered_targets = self._topological_order(target_set)
        visited: list[str] = []
        changed: list[str] = []
        counts: dict[str, int] = {}

        for node_id in ordered_targets:
            state = self._nodes[node_id]
            if state.kind != NodeKind.DERIVED:
                continue
            before_sig = state.signature()
            self._evaluate_derived_node(state)
            visited.append(node_id)
            counts[node_id] = counts.get(node_id, 0) + 1
            if state.signature() != before_sig:
                changed.append(node_id)

        return IncidenceReport(
            triggers=trigger_tuple,
            visited_nodes=tuple(visited),
            changed_nodes=tuple(changed),
            recalculation_counts=counts,
        )

    def descendant_cone(self, node_ids: Sequence[str]) -> tuple[str, ...]:
        """Retourne le cône descendant strict D(node_ids) en ordre topologique."""
        for node_id in node_ids:
            self._require_node(node_id)
        descendants = self._collect_descendants(node_ids)
        return self._topological_order(descendants)

    def get_status(self, node_id: str) -> Status:
        """Retourne le statut épistémique courant d'un nœud."""
        return self._require_node(node_id).status

    def get_snapshot(self, node_id: str) -> NodeSnapshot:
        """Retourne un instantané immuable complet d'un nœud."""
        return self._require_node(node_id).to_snapshot()

    def get_active_clauses(self, node_id: str) -> tuple[str, ...]:
        """Retourne les identifiants des clauses actives justifiant `node_id`."""
        return self._require_node(node_id).active_clauses

    def get_active_premises(self, node_id: str) -> tuple[str, ...]:
        """Retourne les prémisses actives justifiant actuellement `node_id`."""
        return self._require_node(node_id).active_premises

    def get_clauses(self, node_id: str) -> tuple[JustificationClause, ...]:
        """Retourne toutes les clauses attachées à un nœud dérivé."""
        node = self._require_node(node_id)
        if node.kind != NodeKind.DERIVED:
            return ()
        return tuple(self._clauses[cid] for cid in self._node_clauses[node_id])

    def nodes(self) -> tuple[str, ...]:
        """Retourne les identifiants de tous les nœuds enregistrés."""
        return tuple(self._nodes.keys())

    def _require_node(self, node_id: str) -> _NodeState:
        state = self._nodes.get(node_id)
        if state is None:
            raise UnknownNodeError(f"Nœud inconnu : '{node_id}'.")
        return state

    def _next_clause_id(self, target_id: str, polarity: ClausePolarity) -> str:
        prefix = "ref" if polarity == ClausePolarity.REFUTATION else "sup"
        while True:
            self._clause_counter += 1
            candidate = f"{target_id}__{prefix}_{self._clause_counter}"
            if candidate not in self._clauses:
                return candidate

    def _any_reachable(self, *, start: str, targets: set[str]) -> bool:
        visited: set[str] = set()
        queue: deque[str] = deque([start])
        while queue:
            current = queue.popleft()
            for child_id in self._child_edge_counts[current]:
                if child_id in targets:
                    return True
                if child_id not in visited:
                    visited.add(child_id)
                    queue.append(child_id)
        return False

    def _collect_descendants(self, seeds: Sequence[str]) -> set[str]:
        descendants: set[str] = set()
        queue: deque[str] = deque(seeds)
        while queue:
            current = queue.popleft()
            for child_id in self._child_edge_counts[current]:
                if child_id not in descendants:
                    descendants.add(child_id)
                    queue.append(child_id)
        return descendants

    def _topological_order(self, subset: set[str]) -> tuple[str, ...]:
        if not subset:
            return ()

        in_degree: dict[str, int] = {node_id: 0 for node_id in subset}
        for node_id in subset:
            for parent_id in self._parent_edge_counts[node_id]:
                if parent_id in subset:
                    in_degree[node_id] += 1

        ready: list[str] = [
            node_id for node_id, degree in in_degree.items() if degree == 0
        ]
        heapq.heapify(ready)

        ordered: list[str] = []
        while ready:
            current = heapq.heappop(ready)
            ordered.append(current)
            for child_id in self._child_edge_counts[current]:
                if child_id in in_degree:
                    in_degree[child_id] -= 1
                    if in_degree[child_id] == 0:
                        heapq.heappush(ready, child_id)

        if len(ordered) != len(subset):
            raise CycleError("Cycle détecté lors du tri topologique.")

        return tuple(ordered)

    def _evaluate_derived_node(self, state: _NodeState) -> None:
        current_statuses = {
            node_id: node_state.status for node_id, node_state in self._nodes.items()
        }
        clause_ids = self._node_clauses[state.node_id]
        evaluations = [
            _evaluate_clause(self._clauses[cid], current_statuses) for cid in clause_ids
        ]

        support_evals = [
            ev for ev in evaluations if ev.polarity == ClausePolarity.SUPPORT
        ]
        refutation_evals = [
            ev for ev in evaluations if ev.polarity == ClausePolarity.REFUTATION
        ]

        sat_sup = [ev for ev in support_evals if ev.status == ClauseStatus.SATISFIED]
        ref_sup = [ev for ev in support_evals if ev.status == ClauseStatus.REFUTED]
        con_sup = [
            ev for ev in support_evals if ev.status == ClauseStatus.CONTRADICTORY
        ]
        unk_sup = [ev for ev in support_evals if ev.status == ClauseStatus.UNKNOWN]

        sat_ref = [
            ev for ev in refutation_evals if ev.status == ClauseStatus.SATISFIED
        ]

        active_clauses: tuple[str, ...] = ()
        active_premises: tuple[str, ...] = ()
        active_refutation_clauses: tuple[str, ...] = ()
        compromised_clauses = tuple(ev.clause_id for ev in con_sup)
        refuted_clauses = tuple(ev.clause_id for ev in ref_sup)

        if sat_sup and sat_ref:
            status = Status.CONTRADICTORY
            conflict_state = ConflictState.DIRECT
            active_clauses = tuple(ev.clause_id for ev in sat_sup)
            active_premises = _unique_ordered_premises(sat_sup)
            active_refutation_clauses = tuple(ev.clause_id for ev in sat_ref)
        elif sat_sup:
            status = Status.ESTABLISHED
            conflict_state = (
                ConflictState.NEUTRALIZED if con_sup else ConflictState.NONE
            )
            active_clauses = tuple(ev.clause_id for ev in sat_sup)
            active_premises = _unique_ordered_premises(sat_sup)
        elif sat_ref:
            status = Status.REFUTED
            conflict_state = (
                ConflictState.NEUTRALIZED if con_sup else ConflictState.NONE
            )
            active_refutation_clauses = tuple(ev.clause_id for ev in sat_ref)
        elif not support_evals:
            status = Status.UNKNOWN
            conflict_state = ConflictState.NONE
        elif len(ref_sup) == len(support_evals):
            status = Status.REFUTED
            conflict_state = ConflictState.NONE
        elif unk_sup:
            status = Status.UNKNOWN
            conflict_state = (
                ConflictState.UNNEUTRALIZED if con_sup else ConflictState.NONE
            )
        else:
            # Aucune clause de support n'est SATISFIED ni UNKNOWN, toutes les
            # clauses restantes non réfutées sont frappées par une contradiction amont.
            conflict_state = ConflictState.UNNEUTRALIZED
            if self.conflict_policy == ConflictPolicy.PROPAGATE_UNNEUTRALIZED:
                status = Status.CONTRADICTORY
            else:
                status = Status.UNKNOWN

        state.status = status
        state.conflict_state = conflict_state
        state.active_clauses = active_clauses
        state.active_premises = active_premises
        state.active_refutation_clauses = active_refutation_clauses
        state.compromised_clauses = compromised_clauses
        state.refuted_clauses = refuted_clauses
        state.clause_evaluations = tuple(evaluations)
