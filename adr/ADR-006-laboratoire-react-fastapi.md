# ADR-006 : Architecture cible du laboratoire RL — frontend React et backend FastAPI

- **Statut :** Accepté pour P7 le 30 décembre 2026 — P7.1 (moteur partagé et validation), P7.2 (backend FastAPI et contrats de configuration), P7.3 (jobs, persistance et endpoints résultats) P7.4 (frontend React Vite + TypeScript) et P7.5 (recette Docker Compose locale) implémentés ; cadrage `OQ-19` à `OQ-23` tranché
- **Date :** 2026-12-21 (acceptation : 2026-12-30)

## Contexte

Le laboratoire RL envisagé (`docs/09-laboratoire-rl.md`) doit offrir quatre fonctions interactives : édition de la configuration avec visualisation immédiate de la grille, lancement d'entraînements paramétrables, consultation de l'historique et des résultats, et visualisation/rejeu des politiques apprises. Ces fonctions supposent une interface riche, des entraînements Python non bloquants, une persistance des runs et une validation fiable des configurations.

Le projet principal doit rester intact comme livrable de l'énoncé ; son organisation n'est pas adaptée à une interface interactive multi-vues ni à des requêtes concurrentes.

## Décision

Adopter pour le laboratoire une architecture en trois couches séparées du projet principal :

1. **Frontend React** (Vite + TypeScript envisagés) : interface des quatre blocs, rendu de la grille et des courbes, appels HTTP à l'API. **Exigence fondamentale : le frontend ne réimplémente jamais les règles du convoyeur (transition, récompenses, terminaison/troncature, BFS) ni le Q-learning** ; il interroge exclusivement le moteur Python via l'API.
2. **Backend FastAPI (Python)** : API REST versionnée `/api/v1`, validation des entrées (Pydantic), orchestration des runs, service des métriques, politiques et trajectoires.
3. **Moteur RL Python** : environnement, transition, Q-learning, évaluation et BFS, partagé avec la logique de référence (même module que le projet principal, non-régression vérifiée par les cas T1–T9 et les tests existants).

Le laboratoire est isolé dans un espace dédié (par exemple `lab/`) et son développement constitue une phase distincte (P7) après la clôture du projet principal. La grille du laboratoire est fixe 5×5 (`OQ-19` tranchée). La progression en temps réel utilise le polling HTTP périodique en V1 (`OQ-21` tranchée) ; SSE reste différé tant que l'expérience ne le justifie pas. Le déploiement est local uniquement et conteneurisé avec Docker (Docker Compose, ports publiés sur `127.0.0.1`, `OQ-22` tranchée).

## Conséquences

Positives :
- Interface interactive adaptée à la visualisation et au rejeu, sans alourdir le moteur de référence.
- Une seule implémentation des règles côté serveur, testable unitairement et réutilisable.
- API versionnée et documentée (OpenAPI), facile à tester et à faire évoluer.
- Séparation claire des responsabilités : configuration, validation et règles côté serveur, affichage côté client ; le contrat API est l'unique frontière.
- Déploiement local simple et reproductible avec Docker, sans exposition réseau par défaut.

Compromis et coûts :
- Deux applications à maintenir (backend Python et frontend TypeScript) et une chaîne de build frontend.
- Nécessité d'une persistance et d'une gestion de runs asynchrones (`adr/ADR-007`).
- Risque de divergence entre le moteur du projet principal et celui du laboratoire : l'extraction d'un moteur Python partagé (import unique, aucune copie) est obligatoire en P7.1 ; les tests de non-régression T1–T9 et les 192 tests existants servent de garde-fou.

## Alternatives écartées pour la cible

- **Streamlit / ipywidgets** : plus rapide à prototyper, mais moins adapté à une interface multi-vues avec rejeu pas à pas et à une séparation API frontend/backend.
- **Moteur RL entièrement en JavaScript dans le navigateur** : dupliquerait les règles et l'algorithme, avec un risque élevé de divergence avec les résultats de référence et sans persistance serveur fiable.
- **Application desktop locale** : déploiement et partage moins simples qu'une interface web locale.
