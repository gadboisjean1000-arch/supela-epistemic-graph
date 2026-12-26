# SUP-AVANCEMENT-LOGIQUE-01 — Distinction logique / empirique

- Date de formulation et d'approbation conversationnelle : 2026-12-26
- Origine humaine : Jean-François Gadbois
- Formalisation : collaboration Jean-François Gadbois–IA (complément explicitement distinct)
- Statut : CANDIDAT TESTÉ LOCALEMENT, NON CANONISÉ, NON RATIFIÉ
- Portée : démonstration logique élémentaire et contre-exemples synthétiques, pas validation empirique d'IA réelles.

## Principe

La validité d'une déduction établit que sa conclusion découle des prémisses, **pas** que ces prémisses décrivent le réel. La convergence de plusieurs agents sur une réponse ne prouve pas, à elle seule, sa vérité empirique.

Pour un ensemble d'hypothèses H, des contraintes C_i et un ensemble T d'hypothèses vraies dans le cadre considéré :

H* = H ∩ ⋂ C_i.

Si T ⊆ H* et H* ⊆ T, alors H* = T. Cette égalité est conditionnelle : établir empiriquement les inclusions demeure une obligation distincte.

## Contre-exemples et tests

- Une déduction peut être valide malgré une prémisse factuellement fausse.
- Un raisonnement invalide doit être détecté par contre-modèle.
- Plusieurs agents simulés peuvent être unanimement dans l'erreur.
- Les tests unitaires ne sont pas des expériences sur des IA réelles.

Historique de l'échange : première exécution locale rapportée 5/5 PASS, exit code 0, sur un petit script Python temporaire. Les tests joints sont une version explicite et indépendante à réexécuter dans le dépôt; aucune exécution CI ou signature n'est affirmée.

## Autorité et intégration

Cet ajout est isolé sur une branche candidate. Aucun canon, manifeste, registre WORM, signature ou compteur global n'est modifié. La promotion exige revue humaine, contrôle des dépendances et vérification reproductible.
