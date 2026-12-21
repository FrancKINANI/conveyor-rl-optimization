# ADR-003 : Utiliser une politique de comportement epsilon-greedy

- **Statut :** Accepté (bornes ε imposées par l'énoncé ; interpolation linéaire et départage en évaluation à confirmer, `OQ-09`, `OQ-16`)
- **Date :** 2026-12-21

## Contexte

L'agent doit équilibrer l'exploration d'actions inconnues et l'exploitation des estimations Q courantes.

## Décision

Utiliser la sélection d'action epsilon-greedy pendant l'entraînement, sur les **quatre actions** sans exclusion ni masquage. Comparer :
- epsilon fixe = 0,20 ;
- epsilon décroissant de 1,00 à 0,05 (interpolation linéaire retenue dans le prototype v1).

Départager aléatoirement les égalités entre **toutes** les actions maximales pendant l'entraînement, avec le flux d'actions dédié à la graine (`rng.choice(np.flatnonzero(q == q.max()))`). Pendant l'évaluation, fixer epsilon à zéro ; le prototype v1 utilise `np.argmax`, qui départage de façon déterministe par le premier indice (`OQ-16`).

## Conséquences

- Comportement simple à expliquer et à inspecter.
- Les calendriers fixe et décroissant peuvent être comparés expérimentalement.
- Les bornes de ε sont imposées par `subject.xlsx` (`H14`) ; la formule exacte d'interpolation entre les bornes reste à confirmer (`OQ-09`).
- L'évaluation n'est pas contaminée par des actions d'exploration délibérées.
- Le départage déterministe en évaluation peut introduire un biais d'ordre si plusieurs actions restent à égalité ; à trancher avant de modifier les résultats v1 (`OQ-16`).
