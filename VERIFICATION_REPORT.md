# Rapport de vérification locale

Statut: PASS_CODE_LOCAL_RAPPORTÉ (reproduction indépendante NON ÉTABLIE).

```text
=== TÉMOIN D'EXÉCUTION CR-01 À CR-05 ===
Horodatage UTC : 2026-12-06T23:37:52Z
Opérateur      : local_workspace_check
OS             : Linux-6.18.65-x86_64-with-glibc2.39
Python         : 3.12.16

CR-01 (SHA-256 6/6)           : PASS
  - OK : engine/__init__.py (e59b438c27cd9d09d016b8b29ee7cefc80894cc999567758eea6b748b4bfc439)
  - OK : engine/epistemic_graph.py (179f0db3b6d51e921a8772778253e19e392404667b550999b40e9db13c42ca8f)
  - OK : engine/crosswalk_adapter.py (99ea5dd99b03108c40f404a9b111b39b369fa624fc8a64e0b49806435da047fd)
  - OK : tests/__init__.py (5884948f541694f09043ef0515642b91eec4ab864823ededd91307b17db933e7)
  - OK : tests/test_epistemic_graph.py (5454fda9043512ecc6c9dc859d8e58c27bfe9b9d732ab75b9ad7d0698db4951d)
  - OK : tests/test_crosswalk_ce002.py (912fb4940b8236e90bda6aa5ecb9d4a100922fd024f4129525a23a25d66783f5)
CR-02 (Environnement Python)  : PASS [RÉFÉRENCE] (current=3.12.16 (Linux x86_64), accepted=['3.12.16'])
CR-03 (Suite 18/18, 0 skip)   : PASS (ran=18, clean_ok=True)
CR-04 (Protocole mutations)   : PASS
  - MUT-CE001 : {'killed': True, 'failing_tests': ('test_ce001_and_ce002_combined_alternative_clause_survives_contradiction', 'test_ce001_all_clauses_compromised_respects_conflict_policy', 'test_ce001_ca01_ca03_disjunctive_alternative_preserves_established', 'test_dnf_b_hypergraph_clauses_a_and_b_or_c', 'test_diamond_incidence_propagation_topological_single_pass'), 'restored_sha256_ok': True}
  - MUT-CE002 : {'killed': True, 'failing_tests': ('test_ce002_opa_pass_without_evidence_remains_unknown', 'test_unneutralized_contradiction_while_opa_passes'), 'restored_sha256_ok': True}
  - Restauration temporaire OK : True, Dépôt SHA-256 OK : True
  - Revérification finale      : ran=18, clean_ok=True
CR-05 (Témoin horodaté)       : PASS

VERDICT PROTOCOLAIRE : CR-01..CR-05 SATISFAITS [RÉFÉRENCE] (statut reste PASS_CODE_LOCAL_RAPPORTÉ tant que non consigné par opérateur indépendant ; CANDIDAT n'emporte pas promotion automatique)
```
