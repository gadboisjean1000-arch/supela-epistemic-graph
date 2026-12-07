"""Tests unitaires pour le moteur épistémique à clauses (`engine.epistemic_graph`).

Couvre :
  - Séparation SOURCE / DERIVED et protection contre l'altération directe ;
  - Intégrité structurelle du DAG (cycles, doublons, clauses vides) ;
  - CE-001 (CA-01, CA-02, CA-03) : incidence + recalcul sans propagation abusive ;
  - Distinction stricte CONTRADICTOIRE ≠ RÉFUTÉ (critiques #2 et #3) ;
  - Clauses conjonctives B-hypergraphe (A ∧ B) ∨ C (critique #5) ;
  - Propagation topologique sur cône descendant diamant D(A) ;
  - Suppression de clause avec multiplicité d'arêtes partagées ;
  - Clauses de réfutation et contradiction directe.
"""

from __future__ import annotations

import unittest

from engine.epistemic_graph import (
    ClauseStatus,
    ConflictPolicy,
    ConflictState,
    CycleError,
    DerivedNodeMutationError,
    DuplicateClauseError,
    DuplicateNodeError,
    EpistemicGraph,
    NodeKind,
    SourceNodeClauseError,
    Status,
    UnknownClauseError,
    UnknownNodeError,
)


class TestEpistemicGraphBasicsAndIntegrity(unittest.TestCase):
    """Tests de base : création, séparation SOURCE/DERIVED et intégrité DAG."""

    def test_node_creation_defaults_to_unknown(self) -> None:
        graph = EpistemicGraph()
        src = graph.add_source("A")
        drv = graph.add_derived("Z")

        self.assertEqual(src.kind, NodeKind.SOURCE)
        self.assertEqual(src.status, Status.UNKNOWN)
        self.assertEqual(src.conflict_state, ConflictState.NONE)

        self.assertEqual(drv.kind, NodeKind.DERIVED)
        self.assertEqual(drv.status, Status.UNKNOWN)
        self.assertEqual(drv.conflict_state, ConflictState.NONE)
        self.assertEqual(drv.active_clauses, ())
        self.assertEqual(drv.active_premises, ())

    def test_source_and_derived_role_separation(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A")
        graph.add_derived("Z")
        graph.add_clause("Z", ["A"], clause_id="c_A")

        # Un nœud dérivé ne peut pas recevoir une observation externe directe.
        with self.assertRaises(DerivedNodeMutationError):
            graph.set_observed_status("Z", Status.ESTABLISHED)

        # Un nœud source ne peut pas recevoir une clause de justification.
        with self.assertRaises(SourceNodeClauseError):
            graph.add_clause("A", ["Z"])

        # La mise à jour par lot doit être atomique si une cible est dérivée ou inconnue.
        with self.assertRaises(DerivedNodeMutationError):
            graph.set_observed_statuses(
                {"A": Status.ESTABLISHED, "Z": Status.ESTABLISHED}
            )
        self.assertEqual(graph.get_status("A"), Status.UNKNOWN)
        self.assertEqual(graph.get_status("Z"), Status.UNKNOWN)

        with self.assertRaises(UnknownNodeError):
            graph.set_observed_statuses(
                {"A": Status.ESTABLISHED, "INEXISTANT": Status.ESTABLISHED}
            )
        self.assertEqual(graph.get_status("A"), Status.UNKNOWN)

    def test_graph_structural_integrity_and_cycle_rejection(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("SRC")
        graph.add_derived("A")
        graph.add_derived("B")
        graph.add_derived("C")

        with self.assertRaises(DuplicateNodeError):
            graph.add_source("SRC")
        with self.assertRaises(DuplicateNodeError):
            graph.add_derived("A")

        with self.assertRaises(ValueError):
            graph.add_clause("A", [])
        with self.assertRaises(ValueError):
            graph.add_clause("A", ["SRC", "SRC"])
        with self.assertRaises(UnknownNodeError):
            graph.add_clause("A", ["INCONNU"])
        with self.assertRaises(UnknownNodeError):
            graph.add_clause("INCONNU", ["SRC"])

        # Auto-boucle interdite
        with self.assertRaises(CycleError):
            graph.add_clause("A", ["A"])

        # Cycle multi-sauts A -> B -> C -> A interdit
        graph.add_clause("A", ["SRC"], clause_id="c_src_a")
        graph.add_clause("B", ["A"], clause_id="c_a_b")
        graph.add_clause("C", ["B"], clause_id="c_b_c")
        with self.assertRaises(CycleError):
            graph.add_clause("A", ["C"], clause_id="c_cycle")

        # Doublon de clause_id et suppression inconnue
        with self.assertRaises(DuplicateClauseError):
            graph.add_clause("A", ["SRC"], clause_id="c_src_a")
        with self.assertRaises(UnknownClauseError):
            graph.remove_clause("clause_inexistante")


class TestCE001IncidenceAndRecalculation(unittest.TestCase):
    """Validation du contre-exemple CE-001 (CA-01, CA-02, CA-03)."""

    def test_ce001_ca01_ca03_disjunctive_alternative_preserves_established(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A")
        graph.add_source("B")
        graph.add_derived("Z")
        graph.add_clause("Z", ["A"], clause_id="c_A")
        graph.add_clause("Z", ["B"], clause_id="c_B")

        graph.set_observed_statuses({"A": Status.ESTABLISHED, "B": Status.ESTABLISHED})
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)
        self.assertEqual(graph.get_active_clauses("Z"), ("c_A", "c_B"))

        # Déclencheur CE-001 : A devient CONTRADICTOIRE pendant que B reste ÉTABLI
        report = graph.set_observed_status("A", Status.CONTRADICTORY)

        # CA-01 : Z ne passe PAS à INCONNU et reste ÉTABLI grâce à B
        self.assertNotEqual(graph.get_status("Z"), Status.UNKNOWN)
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)

        # CA-03 : Traçabilité exacte de la justification active (B retenue, A exclue)
        snap = graph.get_snapshot("Z")
        self.assertEqual(snap.active_clauses, ("c_B",))
        self.assertEqual(snap.active_premises, ("B",))
        self.assertNotIn("A", snap.active_premises)
        self.assertEqual(snap.compromised_clauses, ("c_A",))
        self.assertEqual(snap.conflict_state, ConflictState.NEUTRALIZED)
        self.assertIn("Z", report.visited_nodes)
        self.assertIn("Z", report.changed_nodes)

    def test_ce001_all_clauses_compromised_respects_conflict_policy(self) -> None:
        # Politique par défaut : ORTHOGONAL_UNKNOWN -> INCONNU (jamais RÉFUTÉ)
        g_unknown = EpistemicGraph(conflict_policy=ConflictPolicy.ORTHOGONAL_UNKNOWN)
        g_unknown.add_source("A", Status.ESTABLISHED)
        g_unknown.add_source("B", Status.ESTABLISHED)
        g_unknown.add_derived("Z")
        g_unknown.add_clause("Z", ["A"], clause_id="c_A")
        g_unknown.add_clause("Z", ["B"], clause_id="c_B")
        self.assertEqual(g_unknown.get_status("Z"), Status.ESTABLISHED)

        g_unknown.set_observed_status("A", Status.CONTRADICTORY)
        self.assertEqual(g_unknown.get_status("Z"), Status.ESTABLISHED)

        g_unknown.set_observed_status("B", Status.CONTRADICTORY)
        snap_unk = g_unknown.get_snapshot("Z")
        self.assertEqual(snap_unk.status, Status.UNKNOWN)
        self.assertNotEqual(snap_unk.status, Status.REFUTED)
        self.assertEqual(snap_unk.conflict_state, ConflictState.UNNEUTRALIZED)
        self.assertEqual(snap_unk.active_clauses, ())
        self.assertEqual(snap_unk.compromised_clauses, ("c_A", "c_B"))

        # Politique stricte : PROPAGATE_UNNEUTRALIZED -> CONTRADICTOIRE (jamais RÉFUTÉ)
        g_prop = EpistemicGraph(conflict_policy=ConflictPolicy.PROPAGATE_UNNEUTRALIZED)
        g_prop.add_source("A", Status.CONTRADICTORY)
        g_prop.add_source("B", Status.CONTRADICTORY)
        g_prop.add_derived("Z")
        g_prop.add_clause("Z", ["A"], clause_id="c_A")
        g_prop.add_clause("Z", ["B"], clause_id="c_B")

        snap_prop = g_prop.get_snapshot("Z")
        self.assertEqual(snap_prop.status, Status.CONTRADICTORY)
        self.assertNotEqual(snap_prop.status, Status.REFUTED)
        self.assertEqual(snap_prop.conflict_state, ConflictState.UNNEUTRALIZED)

    def test_ce001_ca02_no_residual_memory_after_recovery(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A", Status.ESTABLISHED)
        graph.add_source("B", Status.UNKNOWN)
        graph.add_derived("Z")
        graph.add_clause("Z", ["A"], clause_id="c_A")
        graph.add_clause("Z", ["B"], clause_id="c_B")
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)

        graph.set_observed_status("A", Status.CONTRADICTORY)
        self.assertEqual(graph.get_status("Z"), Status.UNKNOWN)
        self.assertEqual(
            graph.get_snapshot("Z").conflict_state, ConflictState.UNNEUTRALIZED
        )

        # CA-02 : lorsque A redevient ÉTABLI, aucune trace résiduelle ne subsiste
        graph.set_observed_status("A", Status.ESTABLISHED)
        snap = graph.get_snapshot("Z")
        self.assertEqual(snap.status, Status.ESTABLISHED)
        self.assertEqual(snap.conflict_state, ConflictState.NONE)
        self.assertEqual(snap.compromised_clauses, ())
        self.assertEqual(snap.active_clauses, ("c_A",))
        self.assertEqual(snap.active_premises, ("A",))


class TestContradictionVsRefutationAndClauses(unittest.TestCase):
    """Validation des critiques #2, #3 et #5 (CONTRADICTOIRE ≠ RÉFUTÉ, DNF)."""

    def test_or_distinguishes_refuted_from_contradictory(self) -> None:
        for policy in (
            ConflictPolicy.ORTHOGONAL_UNKNOWN,
            ConflictPolicy.PROPAGATE_UNNEUTRALIZED,
        ):
            graph = EpistemicGraph(conflict_policy=policy)
            graph.add_source("A")
            graph.add_source("B")
            graph.add_derived("Z")
            graph.add_clause("Z", ["A"], clause_id="c_A")
            graph.add_clause("Z", ["B"], clause_id="c_B")

            # (RÉFUTÉ, RÉFUTÉ) -> RÉFUTÉ
            graph.set_observed_statuses({"A": Status.REFUTED, "B": Status.REFUTED})
            self.assertEqual(graph.get_status("Z"), Status.REFUTED)

            # (RÉFUTÉ, INCONNU) -> INCONNU
            graph.set_observed_statuses({"A": Status.REFUTED, "B": Status.UNKNOWN})
            self.assertEqual(graph.get_status("Z"), Status.UNKNOWN)

            # (RÉFUTÉ, CONTRADICTOIRE) -> jamais RÉFUTÉ
            graph.set_observed_statuses(
                {"A": Status.REFUTED, "B": Status.CONTRADICTORY}
            )
            expected = (
                Status.UNKNOWN
                if policy == ConflictPolicy.ORTHOGONAL_UNKNOWN
                else Status.CONTRADICTORY
            )
            self.assertEqual(graph.get_status("Z"), expected)
            self.assertNotEqual(graph.get_status("Z"), Status.REFUTED)

            # (ÉTABLI, RÉFUTÉ) -> ÉTABLI
            graph.set_observed_statuses({"A": Status.ESTABLISHED, "B": Status.REFUTED})
            self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)
            self.assertEqual(graph.get_active_premises("Z"), ("A",))
            self.assertEqual(graph.get_snapshot("Z").refuted_clauses, ("c_B",))

    def test_and_clause_distinguishes_contradictory_from_refuted(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A")
        graph.add_source("B")
        graph.add_derived("Z")
        graph.add_clause("Z", ["A", "B"], clause_id="c_AB")

        # (INCONNU, CONTRADICTOIRE) : la clause est CONTRADICTORY, jamais REFUTED
        graph.set_observed_statuses(
            {"A": Status.UNKNOWN, "B": Status.CONTRADICTORY}
        )
        snap = graph.get_snapshot("Z")
        self.assertNotEqual(snap.status, Status.REFUTED)
        self.assertEqual(snap.status, Status.UNKNOWN)
        self.assertEqual(snap.clause_evaluations[0].status, ClauseStatus.CONTRADICTORY)

        # (RÉFUTÉ, ÉTABLI) -> RÉFUTÉ
        graph.set_observed_statuses({"A": Status.REFUTED, "B": Status.ESTABLISHED})
        self.assertEqual(graph.get_status("Z"), Status.REFUTED)

        # (RÉFUTÉ, CONTRADICTOIRE) -> RÉFUTÉ mais trace la prémisse contradictoire B
        graph.set_observed_statuses(
            {"A": Status.REFUTED, "B": Status.CONTRADICTORY}
        )
        snap = graph.get_snapshot("Z")
        self.assertEqual(snap.status, Status.REFUTED)
        self.assertEqual(snap.clause_evaluations[0].status, ClauseStatus.REFUTED)
        self.assertEqual(snap.clause_evaluations[0].refuted_premises, ("A",))
        self.assertEqual(snap.clause_evaluations[0].contradictory_premises, ("B",))

    def test_dnf_b_hypergraph_clauses_a_and_b_or_c(self) -> None:
        """Critique #5 : représentation de (A ∧ B) ∨ C par clauses de justification."""
        graph = EpistemicGraph()
        graph.add_source("A")
        graph.add_source("B")
        graph.add_source("C")
        graph.add_derived("Z")
        graph.add_clause("Z", ["A", "B"], clause_id="c1")
        graph.add_clause("Z", ["C"], clause_id="c2")

        # Étape 1 : (ÉTABLI, ÉTABLI, INCONNU) -> ÉTABLI via c1
        graph.set_observed_statuses(
            {"A": Status.ESTABLISHED, "B": Status.ESTABLISHED, "C": Status.UNKNOWN}
        )
        snap1 = graph.get_snapshot("Z")
        self.assertEqual(snap1.status, Status.ESTABLISHED)
        self.assertEqual(snap1.active_clauses, ("c1",))
        self.assertEqual(snap1.active_premises, ("A", "B"))

        # Étape 2 : C -> ÉTABLI => c1 et c2 toutes deux actives
        graph.set_observed_status("C", Status.ESTABLISHED)
        snap2 = graph.get_snapshot("Z")
        self.assertEqual(snap2.status, Status.ESTABLISHED)
        self.assertEqual(snap2.active_clauses, ("c1", "c2"))

        # Étape 3 : A -> CONTRADICTOIRE => Z reste ÉTABLI via c2 uniquement
        graph.set_observed_status("A", Status.CONTRADICTORY)
        snap3 = graph.get_snapshot("Z")
        self.assertEqual(snap3.status, Status.ESTABLISHED)
        self.assertEqual(snap3.active_clauses, ("c2",))
        self.assertEqual(snap3.active_premises, ("C",))
        self.assertEqual(snap3.compromised_clauses, ("c1",))
        self.assertEqual(snap3.conflict_state, ConflictState.NEUTRALIZED)

        # Étape 4 : C -> RÉFUTÉ => Z passe à INCONNU (UNNEUTRALIZED, jamais RÉFUTÉ)
        graph.set_observed_status("C", Status.REFUTED)
        snap4 = graph.get_snapshot("Z")
        self.assertEqual(snap4.status, Status.UNKNOWN)
        self.assertNotEqual(snap4.status, Status.REFUTED)
        self.assertEqual(snap4.conflict_state, ConflictState.UNNEUTRALIZED)
        self.assertEqual(snap4.refuted_clauses, ("c2",))
        self.assertEqual(snap4.compromised_clauses, ("c1",))

        # Étape 5 : A -> ÉTABLI => Z redevient ÉTABLI via c1, conflit apuré
        graph.set_observed_status("A", Status.ESTABLISHED)
        snap5 = graph.get_snapshot("Z")
        self.assertEqual(snap5.status, Status.ESTABLISHED)
        self.assertEqual(snap5.active_clauses, ("c1",))
        self.assertEqual(snap5.active_premises, ("A", "B"))
        self.assertEqual(snap5.conflict_state, ConflictState.NONE)
        self.assertEqual(snap5.compromised_clauses, ())

    def test_refutation_clause_and_direct_contradiction(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A")
        graph.add_source("R")
        graph.add_derived("Z")
        graph.add_clause("Z", ["A"], clause_id="sup_A")
        graph.add_refutation_clause("Z", ["R"], clause_id="ref_R")

        # Réfutation seule satisfaite -> RÉFUTÉ
        graph.set_observed_status("R", Status.ESTABLISHED)
        snap_ref = graph.get_snapshot("Z")
        self.assertEqual(snap_ref.status, Status.REFUTED)
        self.assertEqual(snap_ref.active_refutation_clauses, ("ref_R",))
        self.assertEqual(snap_ref.conflict_state, ConflictState.NONE)

        # Support ET réfutation simultanément satisfaits -> CONTRADICTION DIRECTE
        graph.set_observed_status("A", Status.ESTABLISHED)
        snap_con = graph.get_snapshot("Z")
        self.assertEqual(snap_con.status, Status.CONTRADICTORY)
        self.assertEqual(snap_con.conflict_state, ConflictState.DIRECT)
        self.assertEqual(snap_con.active_clauses, ("sup_A",))
        self.assertEqual(snap_con.active_refutation_clauses, ("ref_R",))


class TestTopologicalIncidenceAndEdgeMultiplicity(unittest.TestCase):
    """Tests sur le cône descendant diamant D(A) et la multiplicité des arêtes."""

    def test_diamond_incidence_propagation_topological_single_pass(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A", Status.ESTABLISHED)
        graph.add_source("B", Status.ESTABLISHED)
        graph.add_source("C", Status.ESTABLISHED)
        graph.add_derived("M1")
        graph.add_derived("M2")
        graph.add_derived("Z")

        graph.add_clause("M1", ["A"], clause_id="m1_A")
        graph.add_clause("M2", ["A"], clause_id="m2_A")
        graph.add_clause("M2", ["B"], clause_id="m2_B")
        graph.add_clause("Z", ["M1", "C"], clause_id="z_M1C")
        graph.add_clause("Z", ["M2"], clause_id="z_M2")

        self.assertEqual(graph.descendant_cone(["A"]), ("M1", "M2", "Z"))
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)

        report = graph.set_observed_status("A", Status.CONTRADICTORY)

        # Ordre topologique strict : M1 et M2 recalculés avant Z, et Z une seule fois
        self.assertEqual(report.recalculation_counts, {"M1": 1, "M2": 1, "Z": 1})
        self.assertLess(
            report.visited_nodes.index("M1"), report.visited_nodes.index("Z")
        )
        self.assertLess(
            report.visited_nodes.index("M2"), report.visited_nodes.index("Z")
        )

        self.assertEqual(graph.get_status("M1"), Status.UNKNOWN)
        self.assertEqual(graph.get_status("M2"), Status.ESTABLISHED)
        self.assertEqual(graph.get_active_premises("M2"), ("B",))
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)
        self.assertEqual(graph.get_active_clauses("Z"), ("z_M2",))
        self.assertEqual(graph.get_active_premises("Z"), ("M2",))

    def test_remove_clause_preserves_shared_edge_multiplicity(self) -> None:
        graph = EpistemicGraph()
        graph.add_source("A", Status.ESTABLISHED)
        graph.add_source("B", Status.ESTABLISHED)
        graph.add_derived("Z")

        # Deux clauses de Z utilisent toutes deux la prémisse A
        graph.add_clause("Z", ["A"], clause_id="c_A_seul")
        graph.add_clause("Z", ["A", "B"], clause_id="c_AB")
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)

        # Suppression de c_A_seul : l'arête A -> Z doit rester active via c_AB
        graph.remove_clause("c_A_seul")
        self.assertEqual(graph.get_status("Z"), Status.ESTABLISHED)
        self.assertEqual(graph.get_active_clauses("Z"), ("c_AB",))
        self.assertEqual(graph.descendant_cone(["A"]), ("Z",))

        # Un changement ultérieur de A doit continuer à se propager à Z
        report = graph.set_observed_status("A", Status.REFUTED)
        self.assertEqual(report.visited_nodes, ("Z",))
        self.assertEqual(graph.get_status("Z"), Status.REFUTED)


if __name__ == "__main__":
    unittest.main()
