# ADR-001 : Utiliser le Q-learning tabulaire

- **Statut :** Accepté (contrainte de l'énoncé)
- **Date :** 2026-12-21

## Contexte

L'énoncé impose explicitement le Q-learning. L'environnement est un petit gridworld discret avec une représentation d'état compacte et quatre actions.

## Décision

Implémenter le Q-learning tabulaire avec une table Q.

## Conséquences

Positives :
- Valeurs directement inspectables.
- Empreinte mémoire faible.
- Calculs à la main et débogage simples.
- Très adapté à l'enseignement et à l'explication de l'apprentissage par différence temporelle.

Compromis :
- Ne passe pas à l'échelle pour de grands espaces d'états ou continus.
- Les valeurs sont spécifiques à la représentation d'état et à la carte choisies.
- Les couples état-action non visités restent mal estimés.

Les Deep Q-Networks et les méthodes de gradient de politique ne font pas partie de la baseline demandée. Ils peuvent être évoqués comme travaux futurs, sans se substituer à l'algorithme requis.
