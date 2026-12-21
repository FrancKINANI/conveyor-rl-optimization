# ADR-003 : Utiliser une politique de comportement epsilon-greedy

- **Statut :** Accepté
- **Date :** 2026-12-21

## Contexte

L'agent doit équilibrer l'exploration d'actions inconnues et l'exploitation des estimations Q courantes.

## Décision

Utiliser la sélection d'action epsilon-greedy pendant l'entraînement. Comparer :
- epsilon fixe = 0,20 ;
- epsilon décroissant de 1,00 à 0,05.

Départager aléatoirement les égalités entre toutes les actions maximales. Pendant l'évaluation, fixer epsilon à zéro.

## Conséquences

- Comportement simple à expliquer et à inspecter.
- Les calendriers fixe et décroissant peuvent être comparés expérimentalement.
- L'interpolation exacte de la décroissance doit être vérifiée dans l'énoncé.
- L'évaluation n'est pas contaminée par des actions d'exploration délibérées.
