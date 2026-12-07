# Supela Epistemic Graph (`v0.1.0-draft`)

Moteur épistémique à clauses de justification (B-hypergraphe), adaptateur Crosswalk découplé (**CE-001** / **CE-002**), protocole de test par mutation **CR-01 à CR-05**, et pack d'ancrage horodaté (**RFC 3161** + **ORCID** + **Zenodo**).

> **Invariant directeur** :
>
> $$\text{Concept} \neq \text{exécution locale} \neq \text{validation externe}$$
>
> | Périmètre | État consigné |
> |:---|:---|
> | **Conceptuel (`CE-001`, `CE-002`)** | `SCELLÉ` |
> | **Exécution locale (`engine/`, `tests/`)** | `PASS_CODE_LOCAL_RAPPORTÉ` (`18/18`, `MUT-CE001` & `MUT-CE002` tués) |
> | **Reproduction indépendante (`CR-01..05_indépendant`)** | `NON ÉTABLIE` |
> | **Cible externe (`engine/crosswalk.py`)** | `NON APPLIQUÉ` |
> | **Cible externe (`Valide`)** | `NON ÉTABLI` |

## Reproduction locale (CR-01 à CR-05)

Zéro dépendance externe — Python 3.12 stdlib uniquement (`Python 3.12.16` référence, ou matrice explicite `--allow-python-versions`):

```bash
python3 scripts/verify_reproduction_protocol.py --operator "<id_operateur>"
```

Exécution directe de la suite unitaire :

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Vérification de l'horodatage cryptographique RFC 3161

1. Vérifier les empreintes du manifeste : `MANIFEST_EPISTEMIC.sha256.json`.
2. Inspecter le jeton horodaté `TIMESTAMP_RFC3161.tsr` et sa requête `TIMESTAMP_RFC3161.tsq` :

```bash
openssl ts -reply -in TIMESTAMP_RFC3161.tsr -text
```

Si les certificats de l'autorité TSA sont fournis (`cacert.pem`, `tsa.crt`) :

```bash
openssl ts -verify -in TIMESTAMP_RFC3161.tsr -queryfile TIMESTAMP_RFC3161.tsq -CAfile cacert.pem -untrusted tsa.crt
```

## Documentation normative & métadonnées

- Registre CE et portes E0–E5 : [`docs/REGISTRE_CE.md`](docs/REGISTRE_CE.md)
- Journal d'exécution brut : [`VERIFICATION_REPORT.md`](VERIFICATION_REPORT.md)
- Métadonnées académiques : [`CITATION.cff`](CITATION.cff), [`.zenodo.json`](.zenodo.json), [`citation.bib`](citation.bib), [`orcid_works_v3.json`](orcid_works_v3.json)
