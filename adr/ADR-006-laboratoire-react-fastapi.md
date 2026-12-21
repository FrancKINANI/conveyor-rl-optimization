# ADR-006 : Architecture cible du laboratoire RL — frontend React et backend FastAPI

- **Statut :** Proposé — non implémenté ; décision à confirmer avant développement du laboratoire
- **Date :** 2026-12-21

## Contexte

Le laboratoire RL envisagé (`docs/09-laboratoire-rl.md`) doit offrir quatre fonctions interactives : édition de la configuration avec visualisation immédiate de la grille, lancement d'entraînements paramétrables, consultation de l'historique et des résultats, et visualisation/rejeu des politiques apprises. Ces fonctions supposent une interface riche, des entraînements Python non bloquants, une persistance des runs et une validation fiable des configurations.

Le projet principal doit rester intact comme livrable de l'énoncé ; son organisation n'est pas adaptée à une interface interactive multi-vues ni à des requêtes concurrentes.

## Décision

Adopter pour le laboratoire une architecture en trois couches séparées du projet principal :

1. **Frontend React** (Vite + TypeScript envisagés) : interface des quatre blocs, rendu de la grille et des courbes, appels HTTP à l'API ; aucun calcul de règle de transition ni de Q-learning côté client.
2. **Backend FastAPI (Python)** : API REST versionnée `/api/v1`, validation des entrées (Pydantic), orchestration des runs, service des métriques, politiques et trajectoires.
3. **Moteur RL Python** : environnement, transition, Q-learning, évaluation et BFS, partagé avec la logique de référence (même module que le projet principal, ou réimplémentation vérifiée par les cas T1–T9).

Le laboratoire est isolé dans un espace dédié (par exemple `lab/`) et son développement constitue une phase distincte (P7) après le rendu du projet principal. La progression temps réel pourra être réalisée par polling ou SSE (`OQ-21`).

## Conséquences

Positives :
- Interface interactive adaptée à la visualisation et au rejeu, sans alourdir le moteur de référence.
- Une seule implémentation des règles côté serveur, testable unitairement et réutilisable.
- API versionnée et documentée (OpenAPI), facile à tester et à faire évoluer.
- Séparation claire des responsabilités : configuration et validation côté serveur, affichage côté client.

Compromis et coûts :
- Deux applications à maintenir (backend Python et frontend TypeScript) et une chaîne de build frontend.
- Nécessité d'une persistance et d'une gestion de runs asynchrones (`adr/ADR-007`).
- Risque de divergence entre le moteur du projet principal et celui du laboratoire : à prévenir par l'extraction d'un moteur commun ou des tests de non-régression stricts.

## Alternatives écartées pour la cible

- **Streamlit / ipywidgets** : plus rapide à prototyper, mais moins adapté à une interface multi-vues avec rejeu pas à pas et à une séparation API frontend/backend.
- **Moteur RL entièrement en JavaScript dans le navigateur** : dupliquerait les règles et l'algorithme, avec un risque élevé de divergence avec les résultats de référence et sans persistance serveur fiable.
- **Application desktop locale** : déploiement et partage moins simples qu'une interface web locale.
