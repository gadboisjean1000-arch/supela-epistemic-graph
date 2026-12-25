# SUP-TEST-AMB-01 — candidat non ratifié

**Auteur/origine humaine de l'axiome : Jean-François Gadbois.**

Axiome original, conservé intact :
> Le progrès naît de la convergence des contributions distinctes, sans exiger l'identité des rôles, des origines ou des connaissances.

Clause complémentaire candidate :
> Aucune convergence ne peut être déclarée lorsque les relations entre les éléments demeurent ambiguës. L'incertitude doit être préservée jusqu'à ce qu'une justification suffisante permette de conclure.

Le moteur `engine/ambiguity_guard.py` distingue `AMBIGU`, `INCONNU` et `JUSTIFIE` (justification **déclarée**, non preuve). Les cas de même symbole et de sens distincts sont bloqués même si une justification textuelle est fournie. Les cas sans provenance sont `INCONNU`. Aucune identité de sens ni convergence réelle n'est certifiée automatiquement.

Exécuter : `python -m unittest tests.test_ambiguity_guard -v` (ou `python -m unittest discover -s tests -p 'test_ambiguity_guard.py' -v`).

**Périmètre :** module isolé et tests candidats ; aucun changement du moteur existant, du manifeste, des preuves historiques, ni promotion au canon. Validation de l'intégration dans le graphe épistémique encore ouverte.
