# Politique de sauvegarde

Ce texte est un objectif **en convergence vers** l'ISO/IEC 27001:2022 A.8.13 et ITSG-33 / NIST SP 800-53 CP-9. Il ne constitue pas une certification et ne déclare pas la conformité.

## Exigences

- Le dépôt doit produire un bundle Git de l'ensemble des références, accompagné du condensé SHA-256 du fichier bundle.
- Le même traitement doit exécuter un essai de restauration : contrôle du condensé, `git bundle verify`, clone depuis le bundle, et comparaison du commit `HEAD` restauré avec le commit `HEAD` de la branche par défaut sur `origin`.
- Le traitement doit échouer si l'une de ces vérifications échoue.
- Le bundle et son condensé doivent être déposés comme artefact du traitement, conservé 90 jours.
- La copie doit rester sur l'infrastructure GitHub, chez le même fournisseur que le dépôt.
- Cette copie ne doit pas être décrite comme une sauvegarde hors site.
- Cette copie ne doit pas être décrite comme une sauvegarde chiffrée.
- Le propriétaire doit décider, hors de ce dépôt, s'il constitue la copie hors site qui manque. Ce dépôt ne doit pas prétendre que cette copie existe.
- Le dépôt ne doit pas revendiquer une certification ISO/IEC 27001, ITSG-33, FIPS, ou toute autre conformité.

## Ce que le traitement fait

Le workflow `.github/workflows/backup.yml` (job `backup-and-restore`) s'exécute chaque lundi à 04:11 UTC, sur déclenchement manuel, et sur les pull requests afin que l'essai soit visible avant fusion. Il récupère les branches et les étiquettes, crée `supela-epistemic-graph.bundle`, écrit `supela-epistemic-graph.bundle.sha256`, rejoue la restauration, puis publie les deux fichiers.

Le condensé porte sur les octets du bundle. Il ne doit pas être confondu avec le manifeste épistémique `MANIFEST_EPISTEMIC.sha256.json`, ni avec une preuve de conformité.

## Écart qui reste au propriétaire

L'artefact vit dans GitHub Actions, sur le même fournisseur, et expire au bout de 90 jours. Une perte du compte ou du fournisseur emporte le dépôt et cette copie. La copie hors site, chiffrée ou non, n'est pas faite ici.
