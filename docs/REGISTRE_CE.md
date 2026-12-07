# Registre des Contre-Exemples Logiques (CE)

> **Invariants directeurs** :
>
> $$\text{Concept} \neq \text{exécution locale} \neq \text{validation externe}$$
>
> $$\text{CONCEPT} \rightarrow \text{LOCAL}_{\text{RAPPORTÉ}} \rightarrow \text{REPRODUIT} \rightarrow \text{CIBLE}_{\text{EXTERNE}}$$
>
> Aucune flèche ne peut être franchie simplement parce que la précédente est verte : chaque frontière exige sa propre preuve. L'intégrité cryptographique d'une trace ($T(P_C) \not\Rightarrow V(P_C)$) et l'exécution locale rapportée (`PASS_CODE_LOCAL_RAPPORTÉ`) ne remplacent ni la reproduction indépendante, ni la preuve sur la cible externe réelle (`engine/crosswalk.py` ou `Valide`).

```text
ÉTAT DU REGISTRE CE

Conceptuel :
CE-001 = SCELLÉ
CE-002 = SCELLÉ

Exécution locale :
18/18 = PASS_CODE_LOCAL_RAPPORTÉ
SHA-256 = ANCRES LOCALES RAPPORTÉES

Reproduction indépendante :
NON ÉTABLIE

Cible externe :
engine/crosswalk.py = NON APPLIQUÉ
Valide = NON ÉTABLI

Promotion interdite tant que CR-01 à CR-05
ne sont pas satisfaits cumulativement par reproduction indépendante.
```

---

## 1. Registre à trois colonnes

| ID | Titre | Rôle | Conceptuel | Exécution locale | Cible externe |
|:---|:---|:---|:---|:---|:---|
| **CE-001** | Propagation abusive de statut | ❌ Règle réfutée | **💎 SCELLÉ** | **✅ `PASS_CODE_LOCAL_RAPPORTÉ`** (`12/12` sur `engine/epistemic_graph.py`) | **⛔ `Valide` : NON ÉTABLI** (code source réel non identifié) · `engine/crosswalk.py` : non intégré |
| **CE-002** | Confusion contrôleur / objet contrôlé | ❌ Règle réfutée | **💎 SCELLÉ** | **✅ `PASS_CODE_LOCAL_RAPPORTÉ`** (`6/6` sur `engine/crosswalk_adapter.py`) | **⏳ `engine/crosswalk.py` (OneDrive) : NON APPLIQUÉ** (intégration de l'adaptateur non réalisée sur l'artefact cible réel) |

---

## 2. Détail conceptuel & Critères d'acceptation

| ID | Règle réfutée | Contre-exemple (Scénario) | Correction Protocole |
|:---|:---|:---|:---|
| **CE-001** | « La contradiction d'un nœud amont rétrograde automatiquement tout son cône descendant à INCONNU. » | Soit $Z$ dépendant de $A$ et $B$. Si $A$ devient CONTRADICTOIRE mais que $B$ est valide et suffit indépendamment à prouver $Z$, forcer $Z$ à INCONNU détruit une preuve valide. | Remplacement de la propagation de statut par le recalcul par incidence : retrait de la prémisse $A$ et réévaluation locale de $Z$ sur ses justifications indépendantes restantes ($B$). |
| **CE-002** | « Si les tests de conformité (OPA) passent (`passed_opa = True`), alors le statut du système est automatiquement `VALIDATED`. » | `OPA_PASS` établit uniquement que le contrôleur OPA s'est exécuté et a réussi ses vérifications de politique, pas que les preuves substantielles des contrôles (`AC-2`, `SC-13`, `IA-2`) ni l'état épistémique du système sont établis (`ÉTABLI`). | Découplage strict : `OPA_PASS` met à jour le nœud source isolé `OPA_TEST_RUNNER` et `processing_status = "PROCESSED"`, tandis que `epistemic_status` de `SYSTEM_COMPLIANCE` est calculé uniquement par `EpistemicGraph` depuis les observations substantielles indépendantes. |

### Critères d'acceptation techniques (CA-01 à CA-05)

- **CA-01 (Non-prolifération)** : la contradiction d'une clause ne rétrograde jamais un nœud dérivé si une clause alternative indépendante demeure `SATISFAITE`.
- **CA-02 (Recalcul pur sans mémoire résiduelle)** : l'évaluation d'un nœud dérivé dépend uniquement de l'état courant de ses prémisses (`Status` à 4 valeurs : `ÉTABLI`, `RÉFUTÉ`, `INCONNU`, `CONTRADICTOIRE`), avec distinction stricte `CONTRADICTOIRE ≠ RÉFUTÉ`.
- **CA-03 (Traçabilité et provenance)** : chaque nœud expose ses `active_clauses`, `active_premises`, `compromised_clauses`, `refuted_clauses` et son `conflict_state` (`AUCUN`, `NEUTRALISÉ`, `NON_NEUTRALISÉ`, `DIRECT`).
- **CA-04 (Séparation Source / Dérivé et B-hypergraphe)** : aucune observation directe ne peut être imposée sur un nœud `DERIVED`, et les dépendances mixtes de type $(A \land B) \lor C$ sont modélisées par clauses conjonctives.
- **CA-05 (Découplage OPA / Vérité système)** : `OPA_TEST_RUNNER` ne peut jamais servir de prémisse suffisante à `SYSTEM_COMPLIANCE`.

---

## 3. Critères de passage au statut `REPRODUIT`

Le passage de **`PASS_CODE_LOCAL_RAPPORTÉ`** à **`PASS_CODE_REPRODUIT`** puis **`PASS_CODE_CIBLE_EXTERNE`** obéit à une règle **fail-closed** et distingue strictement l'auto-exécution locale de la reproduction tierce :

$$\text{CR-01..05}_{\text{local}} \neq \text{CR-01..05}_{\text{indépendant}}$$

$$PASS_{\text{CODE\_REPRODUIT}} \iff \text{CR-01..05}_{\text{indépendant}} \quad (\text{CR-01} \land \text{CR-02} \land \text{CR-03} \land \text{CR-04} \land \text{CR-05})$$

Seule la satisfaction cumulative par un opérateur ou environnement **indépendant** ($\text{CR-01..05}_{\text{indépendant}}$) autorise `PASS_CODE_REPRODUIT`.

### Niveau 1 — Passage `PASS_CODE_LOCAL_RAPPORTÉ` → `PASS_CODE_REPRODUIT` (moteur local)

- **CR-01 — Intégrité des sources ($T(P_C)$)** : les empreintes SHA-256 des 6 fichiers (`engine/__init__.py`, `engine/epistemic_graph.py`, `engine/crosswalk_adapter.py`, `tests/__init__.py`, `tests/test_epistemic_graph.py`, `tests/test_crosswalk_ce002.py`) correspondent octet pour octet aux ancres consignées en section 5 ($T(P_C) \not\Rightarrow V(P_C)$).
- **CR-02 — Matrice d'acceptation Python et zéro dépendance cachée** : exécution réalisée par un opérateur distinct ou dans un environnement isolé conforme à la matrice qualifiée ci-dessous, avec la seule bibliothèque standard (`0` paquet tiers). Le numéro exact de noyau Linux (`Linux 6.18.65 x86_64`) relève de l'**empreinte observée** de l'environnement de référence (section 5), et non d'une contrainte normative permanente bloquant une reproduction après mise à jour mineure du noyau.

$$PASS_{\text{VERSION}} \iff \text{version/environnement appartient à la matrice qualifiée}$$

| Environnement | Statut | Usage autorisé |
|:---|:---|:---|
| `Python 3.12.16` (Linux x86_64, stdlib seule) | **RÉFÉRENCE** | Reproduction principale |
| `Python 3.12.x`, même famille d'OS (stdlib seule) | **CANDIDAT** | Test de compatibilité, pas de promotion automatique |
| `Python 3.12.x`, autre OS (stdlib seule) | **CANDIDAT** | Compatibilité multiplateforme seulement |
| `Python 3.13.x` | **NON QUALIFIÉ** | Doit satisfaire CR-01 à CR-05 puis être admis explicitement dans la matrice |
| `Python < 3.12` | **NON QUALIFIÉ** | Aucun statut de reproduction |
| `Python + dépendance tierce inattendue` | **ÉCHEC CR-02** | Promotion bloquée |

> Une version candidate qui réussit les tests ne s'ajoute jamais silencieusement à la matrice : son admission doit être enregistrée explicitement.

- **CR-03 — Commande canonique et complétude** : la commande exacte ci-dessous retourne le code de sortie `0`, `Ran 18 tests`, `OK`, `0 failures`, `0 errors` et `0 skipped` (`12/12` dans `tests/test_epistemic_graph.py` et `6/6` dans `tests/test_crosswalk_ce002.py`) :

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

- **CR-04 — Test négatif par mutation (obligatoire)** : exécution réussie du protocole de test par mutation (`MUT-CE001` et `MUT-CE002`) démontrant que les assertions détectent effectivement les régressions ciblées, suivie de la restauration exacte des sources, de la revérification `6/6` des SHA-256 et d'un nouveau passage complet `18/18 OK`.
- **CR-05 — Témoin d'exécution horodaté** : archivage de la sortie console brute, de la version Python exacte (`python3 --version`), de l'OS, de l'horodatage UTC et de l'identité de l'opérateur reproducteur indépendant.

> **Règle fail-closed** : l'absence ou l'échec d'un seul des cinq critères **CR-01 à CR-05** (y compris l'absence du test par mutation **CR-04**, toute divergence d'empreinte SHA-256, toute dérive de version Python hors matrice qualifiée, tout échec ou tout test ignoré) interdit toute promotion et maintient le statut à `PASS_CODE_LOCAL_RAPPORTÉ`.

#### Protocole de test par mutation (CR-04)

Exécutable sans modifier le dépôt de travail (travaille sur copie temporaire isolée) :

```bash
python3 scripts/verify_reproduction_protocol.py --operator "<id_operateur>"
```

1. **`MUT-CE001` (`engine/epistemic_graph.py`, dans `_evaluate_derived_node`, branche `elif sat_sup:`)** :
   - **Mutation** : remplacer `status = Status.ESTABLISHED` par `status = Status.UNKNOWN if con_sup else Status.ESTABLISHED` (forcer $Z$ à `INCONNU` dès qu'une prémisse est `CONTRADICTOIRE`, même si une clause indépendante demeure satisfaite).
   - **Attendu (mutant tué)** : la suite échoue avec au moins un test **CE-001** en `FAIL` (notamment `test_ce001_ca01_ca03_disjunctive_alternative_preserves_established` et `test_dnf_b_hypergraph_clauses_a_and_b_or_c`).
2. **`MUT-CE002` (`engine/crosswalk_adapter.py`, dans `CrosswalkEpistemicAdapter.evaluate`)** :
   - **Mutation** : remplacer `"epistemic_status": sys_snap.status.value,` par `"epistemic_status": Status.ESTABLISHED.value if opa_passed else sys_snap.status.value,` (forcer `SYSTEM_COMPLIANCE` à `ÉTABLI` lorsque `opa_passed=True` sans preuve substantielle).
   - **Attendu (mutant tué)** : la suite échoue avec au moins un test **CE-002** en `FAIL` (notamment `test_ce002_opa_pass_without_evidence_remains_unknown`).
3. **Restauration et revérification obligatoires** :
   - Restaurer exactement les fichiers sources (ou détruire la copie temporaire), vérifier la concordance `6/6` des empreintes SHA-256 (`sha256sum -c`), puis ré-exécuter la commande canonique CR-03 et observer `Ran 18 tests`, `0 failures`, `0 errors`, `0 skipped`, `OK`.

### Niveau 2 — Passage vers `PASS_CODE_CIBLE_EXTERNE`

Exige cumulativement :
1. Le franchissement complet des portes `E0` à `E4` (section 4) ;
2. L'exécution indépendante de $\text{CR-01..05}_{\text{indépendant}}$ directement contre l'artefact réel (`engine/crosswalk.py` ou `Valide`) avec sortie brute horodatée.

---

## 4. Validation externe — Tableau des portes `E0` à `E5` (fail-closed)

$$PASS_{\text{CIBLE\_EXTERNE}} \iff E0 \land E1 \land E2 \land E3 \land E4$$

Une seule porte manquante entraîne **`NON PROMU`**.

| Porte | Intitulé | Exigences vérifiables | Application Piste A (`engine/crosswalk.py`) | Application Piste B (`Valide`) | État actuel |
|:---|:---|:---|:---|:---|:---|
| **E0** | **Identité de la cible** | Artefact externe réellement identifié ; provenance consignée ; SHA-256 avant modification ; version/commit identifié ; aucune substitution par artefact similaire. | `engine/crosswalk.py` (+ `graph_exporter.py` si couplé) capturé avec SHA-256 initial. | Dépôt ou fichier source exact de `Valide` identifié avec SHA-256 initial. | ⏳ `Piste A : NON APPLIQUÉ` · ⛔ `Piste B : NON ÉTABLI` |
| **E1** | **Inspection** | API réelle cartographiée ; entrées/sorties identifiées ; dépendances identifiées ; états et règles existants relevés ; contrats voisins relevés. | Cartographie de `evaluate_compliance()`, `passed_opa`, YAML, `AC-2`/`SC-13`/`IA-2` et contrat Neo4j (`EVALUATES`, `MAPS_TO`). | Relevé des classes, signatures réelles et énumérations de statuts de `Valide`. | ⛔ `NON RÉALISÉ` |
| **E2** | **Intégration** | CE-001 adapté à l'API réelle ; CE-002 adapté lorsque pertinent ; aucune autorité supplémentaire créée par l'adaptateur ; 4 statuts distincts ; provenance et clauses préservées. | Suppression de `simulated_passed_controls` et `integrity_status = VALIDATED` ; câblage `EpistemicGraph` / `CrosswalkEpistemicAdapter` ; `OPA_TEST_RUNNER` isolé. | Adaptation stricte du test CE-001 à l'API réelle de `Valide` sans inventer de méthodes. | ⛔ `NON RÉALISÉ` |
| **E3** | **Épreuves** | Test nominal réussi ; CE-001 exécuté ; CE-002 exécuté (si pertinent) ; `MUT-CE001` tué ; `MUT-CE002` tué (si pertinent) ; rejeu final sans mutation réussi ; `0` test ignoré. | Exécution sur le `engine/crosswalk.py` réel (`passed_opa=True` sans preuve $\Rightarrow$ `epistemic_status="INCONNU"`), plus CE-001 et mutations. | Exécution brute de CE-001 + mutation sur le code réel de `Valide` (`0` test ignoré). | ⛔ `NON RÉALISÉ` |
| **E4** | **Reproduction indépendante** | $\text{CR-01..05}_{\text{indépendant}}$ (`CR-01` PASS, `CR-02` PASS, `CR-03` PASS, `CR-04` PASS, `CR-05` PASS) contre l'artefact cible réel. | Témoin horodaté indépendant sur le patch `engine/crosswalk.py`. | Témoin horodaté indépendant sur `Valide`. | ⛔ `NON ÉTABLI` |
| **E5** | **Promotion** | Condition $E0 \land E1 \land E2 \land E3 \land E4$ satisfaite ; relecture souveraine du diff ; nouveaux SHA-256 consignés ; promotion bornée à la seule cible validée. | Promotion de `Cible externe (Crosswalk)` uniquement. | Promotion de `Cible externe (Valide)` uniquement. | 🔒 **`NON PROMU`** |

---

## 5. Environnement observé, ancres cryptographiques ($T(P_C)$) et journal d'exécution

### Environnement observé de référence (empreinte non normative du noyau)

- **Interpréteur Python observé** : `Python 3.12.16` (statut `RÉFÉRENCE` dans la matrice normative CR-02)
- **Empreinte noyau/OS observée** : `Linux 6.18.65 x86_64` (consignée à titre d'empreinte d'exécution ; la compatibilité normative est gouvernée par la matrice de section 3)
- **Dépendances tierces** : aucune (bibliothèque standard uniquement)

### Empreintes SHA-256 vérifiées (ancres locales rapportées)

> Rappel : $T(P_C) \not\Rightarrow V(P_C)$. Une empreinte identique établit que le contenu reproduit correspond au contenu ancré ; elle n'établit pas à elle seule sa correction logique ni sa conformité à la cible externe.

```text
e59b438c27cd9d09d016b8b29ee7cefc80894cc999567758eea6b748b4bfc439  engine/__init__.py
179f0db3b6d51e921a8772778253e19e392404667b550999b40e9db13c42ca8f  engine/epistemic_graph.py
99ea5dd99b03108c40f404a9b111b39b369fa624fc8a64e0b49806435da047fd  engine/crosswalk_adapter.py
5884948f541694f09043ef0515642b91eec4ab864823ededd91307b17db933e7  tests/__init__.py
5454fda9043512ecc6c9dc859d8e58c27bfe9b9d732ab75b9ad7d0698db4951d  tests/test_epistemic_graph.py
912fb4940b8236e90bda6aa5ecb9d4a100922fd024f4129525a23a25d66783f5  tests/test_crosswalk_ce002.py
```

### Journal de vérification locale rapportée

- **Commande canonique exécutée** : `python3 -m unittest discover -s tests -p "test_*.py" -v`
- **Résultat observé localement** : `Ran 18 tests` — `OK` (`0 failures`, `0 errors`, `0 skipped`)
  - `tests/test_epistemic_graph.py` : `12/12` réussis
  - `tests/test_crosswalk_ce002.py` : `6/6` réussis
- **Protocole de test par mutation** (`python3 scripts/verify_reproduction_protocol.py --operator "local_workspace_check"`) : `CR-01..05_local` vérifiés localement (`MUT-CE001` tué, `MUT-CE002` tué, `6/6` SHA-256 restaurés, `18/18` rejoués `OK`), statut maintenu à **`PASS_CODE_LOCAL_RAPPORTÉ`** tant que $\text{CR-01..05}_{\text{indépendant}}$ n'est pas établi.
