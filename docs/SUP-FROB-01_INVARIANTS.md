# SUP-FROB-01 — Registre de protection des invariants

**Origine conceptuelle : Jean-François Gadbois.** Raccordement et tests : contribution collaborative IA. **CANDIDATE : aucune ratification CANON.**

| ID | Invariant / frontière | Contrôle exécutable | Limite |
|---|---|---|---|
| I01 | Orthogonalité définie par un produit scalaire | `test_orthogonality_is_metric_dependent` | N'implique aucune indépendance sémantique |
| I02 | Somme directe H+V ne signifie pas orthogonalité | Spécification SUP-DUAL-FROB-01 §2 | Nécessite une métrique pour l'orthogonalité |
| I03 | Non-Dit ≠ INCONNU ≠ REFUTE ≠ CONFIDENTIEL | Spécification SUP-DUAL-FROB-01 §2 | Non automatisé |
| I04 | Champs horizontaux satisfont theta=0 | `test_horizontal_lifts_off_origin` | Modèle de Heisenberg uniquement |
| I05 | Obstruction non nulle possible | `test_nonflat` | Ne démontre rien sur tous les fibrés Supela |
| I06 | Sas refuse obstruction > tolérance | `test_t1_t2_t3`, `test_detect_bad_gate` | Tolérance ≠ zéro exact |
| I07 | Rejet conserve l'état canonique | `test_t1_t2_t3`, `test_detect_bad_reset` | Pas de test d'effets de bord externes |
| I08 | Rejet produit une trace liée et vérifiable | `test_t1_t2_t3`, `test_tamper_and_deletion` | Pas de stockage WORM ni d'horodatage certifié |
| I09 | Suppression intégrale détectable seulement avec ancrage externe | `test_prefix_deletion_limit` | Limite intentionnellement exposée |
| I10 | Aucune auto-promotion de preuve en autorité | Revue humaine avant fusion | Pas de mécanisme de signature ajouté |
| I11 | Frobenius intégrabilité ≠ Frobenius arithmétique des shtukas | Spécification SUP-DUAL-FROB-01 §3 | Correspondance non démontrée |
| I12 | RESET sur états ≠ projection sur vecteurs tangents | Spécification SUP-DUAL-FROB-01 §4 | Modèle de production non intégré |

Exécution locale reproductible depuis la racine du dépôt : `python -m unittest discover -s tests -p 'test_sup_frob_01.py' -v`.

**Règle de sincérité :** ces tests, même passants, n'établissent que les propriétés du modèle de référence dans le périmètre décrit. Les contrôles documentaires ne sont pas des tests automatisés. Aucun scellement indépendant ni preuve universelle n'est revendiqué.
