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
- **P7.2 (fait)** : backend FastAPI `lab/backend/app` — schémas Pydantic,
  OpenAPI `/api/v1`, routes `config/preset` et `config/validate`, erreurs
  structurées `{code, champ, message}`.
- **P7.3 (fait)** : jobs asynchrones annulables (`jobs.py`, pool borné,
  annulation coopérative), persistance SQLite + artéfacts par run
  (`store.py`), endpoints `POST/GET /api/v1/runs`, détail, annulation,
  métriques, politique, trajectoire rejouable et export JSON/CSV.
- **P7.4 à P7.5** : à venir (frontend React, recette Docker).

## Stockage des runs

Par défaut, les métadonnées sont dans `lab/data/lab.sqlite3` et les
artéfacts dans `lab/data/runs/<id>/` (`config.json`, `training.json`,
`q_table.npy`, `episodes.csv`, `transitions.csv`,
`evaluation_episodes.csv`, `evaluation_metrics.csv`, `metrics.json`).
Le répertoire est surchargeable avec la variable d'environnement
`LAB_DATA_DIR` (utile pour les tests ou un volume Docker). `lab/data/`
est ignoré par Git. Au redémarrage, les runs laissés `en attente` ou
`en cours` sont marqués `échoué`.

## Lancer le backend (P7.3)

```bash
PYTHONPATH=src uv run --no-project --with fastapi --with uvicorn --with numpy \
  --with gymnasium uvicorn app.main:app --app-dir lab/backend \
  --host 127.0.0.1 --port 8000
```

Documentation interactive : `http://127.0.0.1:8000/docs` et OpenAPI
`http://127.0.0.1:8000/openapi.json`.

Routes principales : `GET /api/v1/config/preset`,
`POST /api/v1/config/validate`, `POST/GET /api/v1/runs`,
`GET/DELETE /api/v1/runs/{id}`, `POST /api/v1/runs/{id}/cancel`,
`GET /api/v1/runs/{id}/metrics|policy|trajectory|export`. La progression
est interrogée par polling (`GET /api/v1/runs/{id}`).

Tests du backend (avec les dépendances lab) :

```bash
uv run --no-project --with pytest --with numpy --with pandas \
  --with matplotlib --with gymnasium --with fastapi --with httpx pytest -q
```
