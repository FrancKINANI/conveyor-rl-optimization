# Laboratoire RL interactif (extension P7)

Ce dossier accueille l'extension web du projet (backend FastAPI, jobs,
persistance et frontend React), développée après la clôture P6. Le projet
principal et ses livrables restent inchangés.

## Invariant moteur

Le moteur RL vit dans le paquet partagé `src/conveyor_rl/` et reste l'unique
source de vérité (transition, récompenses, environnement Gymnasium,
Q-learning, entraînement, évaluation, BFS, validation de configuration).

Tout code du laboratoire importe le moteur via le point d'entrée unique
`conveyor_rl.engine` et ne réimplémente aucune règle métier. Le frontend ne
calcule ni transition, ni récompense, ni BFS, ni terminaison/troncature, ni
évaluation, ni Q-learning : il consomme exclusivement l'API FastAPI.

## Avancement

- **P7.1 (fait)** : moteur partagé exposé par `conveyor_rl.engine` ;
  validation structurelle et conformité sujet (`strict`/`libre`) dans
  `conveyor_rl.lab_config`.
- **P7.2 à P7.5** : à venir (contrats API/backend, jobs et persistance,
  frontend React, recette Docker).
