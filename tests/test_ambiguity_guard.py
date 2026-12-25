"""Tests adversariaux candidats SUP-TEST-AMB-01."""
import unittest
from engine.ambiguity_guard import Interpretation, Statut, evaluer_convergence


class TestAmbiguityGuard(unittest.TestCase):
    def test_zero_sens_distincts(self):
        a = Interpretation("0", "absence de quantité", "A")
        b = Interpretation("0", "état initial", "B")
        self.assertEqual(evaluer_convergence(a, b).statut, Statut.AMBIGU)

    def test_justification_ne_force_pas_identite(self):
        a = Interpretation("0", "absence", "A")
        b = Interpretation("0", "départ", "B")
        self.assertEqual(evaluer_convergence(a, b, "semblables").statut, Statut.AMBIGU)

    def test_sens_identique_sans_preuve(self):
        a = Interpretation("0", "absence", "A")
        b = Interpretation("0", "absence", "B")
        self.assertEqual(evaluer_convergence(a, b).statut, Statut.INCONNU)

    def test_justification_declaree(self):
        a = Interpretation("0", "absence", "A")
        b = Interpretation("0", "absence", "B")
        self.assertEqual(evaluer_convergence(a, b, "relation documentée").statut, Statut.JUSTIFIE)

    def test_provenance_manquante(self):
        a = Interpretation("0", "absence", "")
        b = Interpretation("0", "absence", "B")
        self.assertEqual(evaluer_convergence(a, b, "relation").statut, Statut.INCONNU)


if __name__ == "__main__":
    unittest.main()
