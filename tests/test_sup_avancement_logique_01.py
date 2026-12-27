"""SUP-AVANCEMENT-LOGIQUE-01: tests illustratifs, sans vérité empirique inférée."""
import itertools
import unittest


def entails(premises, conclusion, variables):
    """Vérifie P |= Q par énumération exhaustive d'un univers booléen fini."""
    for values in itertools.product((False, True), repeat=len(variables)):
        world = dict(zip(variables, values))
        if all(p(world) for p in premises) and not conclusion(world):
            return False
    return True


class TestLogicalEmpiricalDistinction(unittest.TestCase):
    def test_valid_modus_ponens(self):
        p = lambda w: w['p']
        implies = lambda w: not w['p'] or w['q']
        self.assertTrue(entails([p, implies], lambda w: w['q'], ['p', 'q']))

    def test_valid_argument_false_actual_premise(self):
        # Dans le monde choisi, p est faux, mais p |= p reste valide.
        self.assertTrue(entails([lambda w: w['p']], lambda w: w['p'], ['p']))
        actual_world = {'p': False}
        self.assertFalse(actual_world['p'])

    def test_invalid_inference_has_countermodel(self):
        self.assertFalse(entails([lambda w: w['p']], lambda w: w['q'], ['p', 'q']))

    def test_unanimous_simulated_agents_can_be_wrong(self):
        predictions = [True, True, True]
        observed_value = False
        self.assertEqual(len(set(predictions)), 1)
        self.assertNotEqual(predictions[0], observed_value)

    def test_set_equality_requires_both_inclusions(self):
        truth = {'h1'}
        admissible = {'h1', 'h2'}
        self.assertTrue(truth <= admissible)
        self.assertFalse(admissible <= truth)
        self.assertNotEqual(truth, admissible)
        admissible = {'h1'}
        self.assertTrue(truth <= admissible and admissible <= truth)
        self.assertEqual(truth, admissible)


if __name__ == '__main__':
    unittest.main()
