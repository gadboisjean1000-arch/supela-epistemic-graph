# SUP-REFUTATION-DEPENDANCES-01 — Révision ciblée après réfutation

- Origine humaine : Jean-François Gadbois
- Formalisation : collaboration Jean-François Gadbois–IA, complément distinct
- Date de formulation : 2026-12-26
- Statut : CANDIDAT, NON TESTÉ, NON CANONISÉ
- Lien : SUP-AVANCEMENT-LOGIQUE-01

## Formulation brute (sens exprimé par Jef)

Ce sont les preuves réfutées qui changent les conditions du raisonnement et imposent de réexaminer les conclusions concernées, plutôt que de tout recalculer ou de déclarer automatiquement toutes les conclusions fausses.

## Formalisation candidate

Soit G=(V,E) un graphe orienté de dépendances justificatives, et p une preuve réfutée. Le cône de dépendance D(p) est l'ensemble des nœuds atteignables depuis p selon les arêtes de dépendance, sous réserve que le sens des arêtes soit explicitement défini.

Lors d'une réfutation de p :
1. Conserver l'état antérieur, la source et la trace de réfutation.
2. Marquer les conclusions dépendantes pour réévaluation, sans leur attribuer automatiquement le statut FAUX ou RÉFUTÉ.
3. Réévaluer les clauses de justification concernées et les preuves alternatives encore valides.
4. Préserver les nœuds indépendants, sous réserve que le graphe représente toutes les dépendances pertinentes.
5. Comparer les résultats à un recalcul complet de référence.

## Invariant candidat

Réfutation d'une preuve ≠ réfutation automatique de toutes ses conclusions.

L'économie de calcul ne doit pas diminuer les exigences de preuve. Une réévaluation incrémentale ne peut prétendre à l'équivalence avec un recalcul complet sans hypothèses explicites (graphe complet, dépendances correctes, propagation des changements, sémantique des clauses) et tests adversariaux reproductibles.

## Limites et gouvernance

Ce document n'est ni une preuve d'optimisation ni un résultat de benchmark. Aucun test nouveau, signature, promotion CANON, mise à jour de compteur global ou modification du corpus normatif n'est affirmé. Revue humaine et vérification indépendante requises avant toute promotion.
