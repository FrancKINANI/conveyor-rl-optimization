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
  (`repository.py`), service d'exécution (`execution.py`), services de
  résultats (`results.py`) et d'orchestration (`service.py`), routes
  FastAPI minces (`main.py`), erreurs métier (`errors.py`), endpoints
  `POST/GET /api/v1/runs`, détail, annulation, métriques, politique,
  trajectoire rejouable et export JSON/CSV.
- **P7.4 (fait)** : frontend React + TypeScript (Vite) dans `lab/frontend/` —
  éditeur de configuration 5×5 avec validation serveur, lanceur d'entraînement
  et polling, historique/courbes/métriques, politique gloutonne et rejeu pas à
  pas ; consommation exclusive de l'API `/api/v1`, garde-fou d'architecture et
  tests Vitest.
- **P7.5 (fait)** : recette locale — `lab/backend/Dockerfile` (utilisateur non
  root, `LAB_DATA_DIR=/app/lab/data`), `lab/frontend/Dockerfile` (build Vite +
  nginx qui relaie `/api/` vers `backend:8000`), `lab/docker-compose.yml`
  (ports `127.0.0.1:8000` et `127.0.0.1:8080`, volume persistant `lab-data`),
  test de fumée E2E `lab/scripts/smoke_test.py`.

## Architecture du backend

Le cycle de vie des jobs et les règles métier sont séparés du transport
HTTP ; seul `main.py` importe FastAPI/Starlette (vérifié par
`tests/test_lab_architecture.py`).

| Module | Responsabilité |
|---|---|
| `errors.py` | Exceptions métier (`LabError` et sous-classes) traduites en HTTP structuré par `main.py` |
| `repository.py` | `RunRepository` : index SQLite, artéfacts atomiques JSON/NPZ/CSV, reprise/nettoyage |
| `execution.py` | `RunExecutionService` : entraînement, évaluation et écriture des artéfacts via le moteur et le repository, sans threads ni HTTP |
| `jobs.py` | `JobManager` : file `ThreadPoolExecutor` bornée, transitions de statut, progression, annulation coopérative |
| `results.py` | `RunResultService` : métriques, politique, trajectoire, export, contrôle d'intégrité |
| `service.py` | `RunService` : validation, création multi-runs, annulation, suppression, lecture |
| `main.py` | Adaptateur FastAPI : validation Pydantic, routage, sérialisation, handlers d'erreurs |

## Stockage des runs

Par défaut, les métadonnées sont dans `lab/data/lab.sqlite3` et les
artéfacts dans `lab/data/runs/<id>/` (`config.json`, `training.json`,
`q_table.npy`, `episodes.csv`, `transitions.csv`,
`evaluation_episodes.csv`, `evaluation_metrics.csv`, `metrics.json`).
Le répertoire est surchargeable avec la variable d'environnement
`LAB_DATA_DIR` (utile pour les tests ou un volume Docker). `lab/data/`
est ignoré par Git. Au redémarrage, les runs laissés `en attente` ou
`en cours` sont marqués `échoué` et leurs artéfacts partiels supprimés
(`RunRepository.recover_interrupted_runs`).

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

## Lancer le frontend (P7.4)

```bash
cd lab/frontend
npm install
npm run dev
```

L'interface est servie sur `http://127.0.0.1:5173` et redirige `/api` vers le
backend `127.0.0.1:8000`. Tests et build : `npm test` et `npm run build`
(détails dans `lab/frontend/README.md`).

## Lancer la stack Docker locale (P7.5)

```bash
docker compose -f lab/docker-compose.yml up -d --build --wait
docker compose -f lab/docker-compose.yml ps
```

- Frontend : `http://127.0.0.1:8080` (nginx sert le build React et relaie `/api/` vers le backend).
- Backend : `http://127.0.0.1:8000` (documentation `/docs`).
- Les ports ne sont publiés que sur `127.0.0.1` ; aucune authentification (usage local mono-utilisateur).
- SQLite et artéfacts vivent dans le volume nommé `lab-data` monté sur `/app/lab/data` : les runs survivent aux redémarrages et à `docker compose down` (sans `-v`).
- Le build utilise `network: host` pour résoudre les paquets (`pip`/`npm`) dans les environnements où le DNS de BuildKit est restreint.

Test de fumée E2E (parcours complet : page, préréglage, validation, run, polling, métriques, politique, trajectoire, exports, suppression) :

```bash
python3 lab/scripts/smoke_test.py --base-url http://127.0.0.1:8080
```

Arrêt : `docker compose -f lab/docker-compose.yml down` (ajouter `-v` pour effacer aussi les données).
