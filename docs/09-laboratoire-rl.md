# 9. Laboratoire RL interactif — conception cible (extension future)

> **Statut : conception cadrée et acceptée pour P7 ; P7.1, P7.2, P7.3, P7.4 et P7.5 implémentés le 30 décembre 2026.** Ce document décrit le laboratoire RL prévu **après le rendu du projet principal**. Il ne modifie ni le périmètre, ni les livrables, ni le projet principal. La pile technique (React, FastAPI, persistance) et les choix `OQ-19` à `OQ-23` sont tranchés (`adr/ADR-006` et `adr/ADR-007` acceptés pour P7). P6 est clôturé le 30 décembre 2026 ; le moteur partagé est exposé par `conveyor_rl.engine`, la validation structurelle/conformité sujet (`strict`/`libre`) par `conveyor_rl.lab_config`, le backend FastAPI (`lab/backend/app`) expose les schémas Pydantic, les routes de configuration `/api/v1`, les jobs asynchrones annulables, la persistance SQLite + artéfacts et les endpoints de résultats, le frontend React (`lab/frontend`) consomme exclusivement cette API, et la recette locale Docker Compose (`lab/docker-compose.yml`, `lab/scripts/smoke_test.py`) est validée.

## 9.1 Vision et positionnement

Le projet principal répond aux exigences de l'énoncé. Le **laboratoire RL** est une extension pédagogique et exploratoire : il transforme le moteur RL en une application interactive permettant de modifier l'environnement, de lancer des entraînements paramétrables, de comparer des runs et de rejouer les politiques apprises.

Principes directeurs :

1. **Exigence fondamentale — une seule source de vérité** : le moteur RL (transition, récompenses, terminaison/troncature, environnement, Q-learning, entraînement, évaluation, BFS) vit côté backend Python. Le frontend **ne réimplémente jamais** ces règles ni le Q-learning ; il interroge exclusivement le moteur via l'API FastAPI et se contente d'afficher et de transmettre les paramètres.
2. **Compatibilité avec la sémantique validée** : les règles de transition, les récompenses additives (`−1`, `−3`, `+20`, `−20`) et la distinction `terminated` / `truncated` restent identiques à celles du sujet et de `docs/03`–`docs/04`.
3. **Reproductibilité** : chaque run conserve un instantané de la configuration, des paramètres d'entraînement, des graines et de la version du moteur.
4. **Extension séparée** : le laboratoire ne remplace pas les livrables du projet ; le projet principal reste la référence du rendu.

## 9.2 Fonctionnalités cibles

Les quatre blocs fonctionnels envisagés sont les suivants.

### 9.2.1 Configuration de l'environnement

- Dimension de grille **fixe 5×5** (`OQ-19` tranchée). Modifier les paramètres édités : murs, `A`, `B`, dépôt, positions de départ, compteur (`max`, `initial`), valeur de reset (`2` ou `1`), récompenses et limite d'épisode.
- Proposer deux modes (`OQ-23`) :
  - **Sujet strict** (mode par défaut, préréglage « sujet ») : grille 5×5, exactement 3 murs uniques, 2 départs distincts, cases `A`, `B`, `D` distinctes et traversables, chaque départ atteint `D` en `6–16` pas en référence (`reset = 2`) **et** en variante (`reset = 1`), récompenses additives imposées `−1 / −3 / +20 / −20`, compteur maximal `2` (valeur initiale `0..2`), reset `2` ou `1`, limite de 50 pas. Le backend **refuse** toute configuration non conforme et les runs sont marqués conformes au sujet.
  - **Mode libre** : mêmes contrôles techniques de sécurité (bornes, cases distinctes, pas de chevauchement, BFS), mais les murs, récompenses, compteur, reset ou limite d'épisode peuvent s'écarter du sujet. Le backend renvoie des avertissements (départ insoluble, distance hors `6–16`) et l'interface marque explicitement les runs « hors sujet » ; aucune revendication de conformité au sujet. Le mode libre utilise le même moteur et les mêmes règles de dynamique : seuls les paramètres de configuration changent.
- Visualiser **immédiatement** la grille mise à jour (rendu canvas/SVG en direct) à partir des données de configuration, sans calcul de règle côté client.
- Valider la configuration en continu côté serveur : coordonnées dans les bornes, murs uniques, absence de chevauchement entre cases spéciales et murs, au moins un départ valide.
- **Valider chaque nouvelle grille avant tout entraînement** : BFS sur le moteur RL partagé pour vérifier que chaque départ atteint `D`, calculer la distance minimale, contrôler la plage 6–16 en mode sujet strict et la solubilité sous `reset = 1` (méthodologie : `docs/04-environment-specification.md` §4.2).
- Signaler les avertissements utiles : départ insoluble, dépôt inatteignable, taille de la table Q recalculée (`n_positions × (max_compteur + 1) × 4`).
- Proposer un **préréglage sujet** (carte 5×5, paramètres de l'énoncé) et une réinitialisation.

### 9.2.2 Entraînement

- Lancer un entraînement avec les paramètres choisis : `alpha`, `gamma`, mode d'exploration (`epsilon` fixe ou décroissant, bornes), nombre d'épisodes, graines aléatoires, nombre d'épisodes d'évaluation et graines d'évaluation.
- Lancer un ou plusieurs runs (par exemple les deux stratégies d'exploration sur plusieurs graines) et suivre leur progression.
- Permettre l'annulation d'un run en cours et afficher un état clair (`en attente`, `en cours`, `terminé`, `échoué`, `annulé`).
- Conserver les tables Q, les politiques gloutonnes, les courbes d'apprentissage et les métriques d'évaluation.

### 9.2.3 Analyse des résultats

- Consulter l'historique des entraînements précédents (liste, filtres, date, configuration, graines).
- Afficher les courbes d'apprentissage (taux de réussite, récompense, moyenne mobile).
- Afficher les métriques d'évaluation : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites, par graine et agrégées.
- Comparer plusieurs runs ou scénarios (grille initiale vs variante) et recharger un run sans le ré-entraîner.

### 9.2.4 Visualisation de la politique

- Afficher sur la grille la politique gloutonne apprise (flèches ou carte de valeurs Q pour un compteur donné ; distinguer les états non visités).
- Observer le déplacement de l'agent pas à pas, avec le compteur courant et les événements (blocage, transfert `A → B`, réussite, troncature).
- Rejouer une trajectoire : lecture/pause, avance pas à pas, vitesse réglable, choix du départ et de la graine d'évaluation.
- Superposer éventuellement le chemin optimal BFS ou la distance restante pour comparer politique apprise et optimalité.

## 9.3 Exigences du laboratoire

Les identifiants `LAB-FR-xx` et `LAB-NFR-xx` sont distincts de ceux du projet principal (`FR-xx`, `NFR-xx`).

### 9.3.1 Exigences fonctionnelles

| ID | Exigence |
|---|---|
| LAB-FR-01 | Permettre l'édition de la configuration de l'environnement (grille fixe 5×5, mode strict/libre, murs, `A`, `B`, dépôt, départs, compteur, reset, récompenses, limite d'épisode). |
| LAB-FR-02 | Afficher la grille mise à jour immédiatement après chaque modification. |
| LAB-FR-03 | Valider la configuration côté serveur et afficher les erreurs en français ; avertir si un départ est insoluble ou si le dépôt est inatteignable. |
| LAB-FR-04 | Fournir un préréglage « sujet » reproduisant la configuration de référence et une action de réinitialisation. |
| LAB-FR-05 | Lancer un entraînement paramétrable : `alpha`, `gamma`, `epsilon`, nombre d'épisodes, graines d'entraînement, protocole d'évaluation et graines d'évaluation. |
| LAB-FR-06 | Exécuter un ou plusieurs runs et exposer leur statut et leur progression ; permettre l'annulation. |
| LAB-FR-07 | Persister chaque run : configuration, hyperparamètres, graines, courbes, métriques, table Q, politique et journal de transitions. |
| LAB-FR-08 | Lister, filtrer, recharger et comparer les runs passés sans ré-entraînement. |
| LAB-FR-09 | Afficher les courbes d'apprentissage et les métriques d'évaluation par graine et agrégées. |
| LAB-FR-10 | Afficher la politique gloutonne sur la grille pour un compteur donné (flèches ou valeurs Q, états non visités distingués). |
| LAB-FR-11 | Rejouer une trajectoire pas à pas (lecture, pause, vitesse, choix du départ et de la graine) avec compteur et événements visibles. |
| LAB-FR-12 | Exporter les données utiles (configuration JSON, journal CSV, métriques) dans un format compatible avec les livrables du projet. |

### 9.3.2 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| LAB-NFR-01 | Le laboratoire est isolé du projet principal : aucune régression des livrables de l'énoncé. |
| LAB-NFR-02 | Le moteur RL est unique et exécuté côté backend ; le frontend n'implémente aucune règle de transition, de récompense, de BFS, de terminaison/troncature, d'évaluation ou de Q-learning et consomme exclusivement l'API. |
| LAB-NFR-03 | Toute entrée est validée côté serveur ; aucun code fourni par l'utilisateur n'est exécuté ; grille fixe 5×5 et bornes explicites sur les murs, le compteur, les épisodes et les runs simultanés. |
| LAB-NFR-04 | Les runs sont reproductibles : version du moteur, configuration complète et graines sont enregistrées. |
| LAB-NFR-05 | La grille réagit en moins de 100 ms ; un entraînement long ne bloque pas l'interface (exécution asynchrone). |
| LAB-NFR-06 | Le moteur reste testable par fonctions pures (tests unitaires, non-régression sur les cas T1–T9, tests de contrat API, tests E2E frontend). |
| LAB-NFR-07 | Les erreurs API sont structurées et lisibles ; les messages affichés sont en français. |
| LAB-NFR-08 | Le déploiement local reste simple ; CORS et accès restreints par défaut ; aucune dépendance à un service externe obligatoire. |
| LAB-NFR-09 | L'interface est utilisable sur desktop et tablette (mise en page responsive, contrastes suffisants). |
| LAB-NFR-10 | Les décisions de persistance et de files d'exécution sont documentées et réversibles sans casser l'historique. |

## 9.4 Architecture cible

```text
┌─────────────────────────────────────────────┐
│  Frontend React (Vite + TypeScript)         │
│  Configuration · Entraînement · Analyse ·   │
│  Politique et rejeu                         │
└──────────────────┬──────────────────────────┘
                   │ HTTP / JSON  (/api/v1)
┌──────────────────▼──────────────────────────┐
│  Backend FastAPI (Python)                   │
│  Validation Pydantic · REST · jobs          │
└──────────────────┬──────────────────────────┘
                   │ appels Python
┌──────────────────▼──────────────────────────┐
│  Moteur RL Python                           │
│  transition · ConveyorGridEnv · Q-learning  │
│  évaluation · BFS · sérialisation           │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  Persistance                                │
│  métadonnées (SQLite) · artéfacts (JSON/NPZ)│
└─────────────────────────────────────────────┘
```

**Rôles des couches :**

- **Frontend React** (`lab/frontend`, Vite + TypeScript) : quatre vues principales (éditeur de configuration, lanceur d'entraînement, analyse/historique, visualisation de politique et rejeu). Il gère l'état d'affichage et appelle l'API via un client HTTP unique (`src/api.ts`) ; **aucune règle de transition, de récompense, de BFS, de terminaison/troncature, d'évaluation ou de Q-learning n'est implémentée côté client**. Garde-fou : `tests/test_lab_architecture.py` vérifie qu'aucun autre module n'appelle `fetch` ni ne code en dur les routes, et que les vues n'importent ni ne redéfinissent le moteur.
- **Backend FastAPI** : expose une API REST versionnée `/api/v1`, valide les requêtes, orchestre les runs et sert les métriques, politiques et trajectoires. Documentation OpenAPI générée. Les responsabilités sont séparées du transport HTTP (`D-32`) : `main.py` (adaptateur FastAPI mince : routage, sérialisation, handlers d'erreurs), `service.py` (`RunService` : validation, création multi-runs, annulation, suppression), `jobs.py` (`JobManager` : file bornée, statuts, progression, annulation), `execution.py` (`RunExecutionService` : entraînement/évaluation/artéfacts via le moteur, sans threads ni HTTP), `repository.py` (`RunRepository` : SQLite + artéfacts atomiques + reprise/nettoyage), `results.py` (`RunResultService` : métriques, politique, trajectoire, export, intégrité) et `errors.py` (exceptions métier). Seul `main.py` importe FastAPI/Starlette, garde-fou testé par `tests/test_lab_architecture.py`.
- **Moteur RL Python** : encapsule les règles validées du sujet et reste partagé avec le projet principal (même module) pour éviter deux implémentations divergentes ; non-régression obligatoire sur T1–T9 et les vecteurs de référence.
- **Persistance** : métadonnées de runs dans SQLite et artéfacts volumineux (tables Q, journaux, trajectoires) dans des fichiers JSON/NPZ/CSV versionnés par run (`OQ-20` tranchée, `adr/ADR-007` accepté). Le schéma est figé en L3 (P7.3) : `meta.schema_version = 1` et table `runs` (`lab/data/lab.sqlite3` par défaut, répertoire surchargeable par `LAB_DATA_DIR`). Chaque run persiste `config.json`, `training.json`, `q_table.npy`, `episodes.csv`, `transitions.csv`, `evaluation_episodes.csv`, `evaluation_metrics.csv` et `metrics.json` dans `runs/<id>/`. Au redémarrage, les runs restés `en attente` ou `en cours` sont marqués `échoué` (`RunRepository.recover_interrupted_runs`, appelé par `JobManager`) et leurs artéfacts partiels sont nettoyés. En déploiement Docker local, SQLite et artéfacts sont montés sur des volumes persistants.

**Contrat API (figé en P7.2 pour les routes de configuration, étendu en P7.3 pour les runs et résultats) :** API REST JSON versionnée `/api/v1`, schémas Pydantic (`lab/backend/app/schemas.py`) et documentation OpenAPI générée (`/openapi.json`, `/docs`). Les erreurs sont structurées `{"errors": [{"code", "champ", "message"}]}`, avec des messages en français ; l'interface affiche ces messages. Aucun endpoint ne demande au client de calculer une transition, une récompense, un BFS, une évaluation ou une mise à jour Q : le serveur renvoie directement les configurations validées, métriques, politiques et trajectoires prêtes à afficher.

- `GET /api/v1/config/preset` renvoie l'objet `ConfigPayload` du préréglage sujet (grille 5×5, mode `strict`).
- `POST /api/v1/config/validate` accepte un `ConfigPayload` et renvoie `ConfigValidationResponse` : `mode`, `valid`, `subject_compliant`, `errors`, `warnings`, `reference_distances`, `variant_distances`. Les erreurs de schéma, de type ou de JSON renvoient HTTP `422` avec `ErrorResponse` ; les erreurs métier (bornes, chevauchements, insolubilité, conformité sujet) renvoient HTTP `200` avec `valid=false` et la liste `errors`. Toutes les erreurs HTTP (404 introuvable, 405 méthode non autorisée, 422) utilisent le même enveloppement `{"errors": [{"code", "champ", "message"}]}` avec un message en français.
- Le mode `strict` est la valeur par défaut ; `libre` produit des avertissements BFS non bloquants et `subject_compliant=false`.

**Runs et résultats (P7.3) :**

- `POST /api/v1/runs` accepte `RunCreateRequest` (`config`, `training`, `nom` optionnel). La configuration est revalidée par `validate_lab_config` : en mode `strict`, toute violation renvoie `422` avec les erreurs structurées sans créer de run ; en mode `libre`, le run est créé et marqué `subject_compliant=false`. La demande crée `len(modes_exploration) × len(graines_entrainement)` runs (par défaut 2 modes × 3 graines = 6), chacun avec un identifiant, un instantané immuable de la configuration, de sa validation et des paramètres d'entraînement. `TrainingPayload` borne `alpha ∈ (0, 1]`, `gamma ∈ [0, 1)`, `episodes ∈ [1, 10 000]`, graines dans `[0, 1 000 000]` uniques, `1–6` graines d'entraînement, `1–200` graines d'évaluation, `eps_debut ≥ eps_fin`, et au plus `12` runs par demande ; le nombre de runs actifs est plafonné (`409 trop_de_runs_actifs`). Les runs sont exécutés dans un `ThreadPoolExecutor` borné (`lab/backend/app/jobs.py`, `JobManager`), avec annulation coopérative par callbacks moteur (`on_episode`, `cancel_check`, `TrainingCancelled`) ; l'exécution effective et l'écriture des artéfacts sont déléguées à `RunExecutionService` (`execution.py`) et `RunRepository` (`repository.py`).
- `GET /api/v1/runs` liste l'historique avec filtres `status`, `mode`, `exploration_mode`, `seed`, `subject_compliant` et pagination `limit`/`offset`. `GET /api/v1/runs/{id}` renvoie le détail, le statut, la progression (`episodes_done`, `episodes_total`, `percent`) et l'erreur éventuelle. `POST /api/v1/runs/{id}/cancel` annule un run `en attente`/`en cours` (idempotent sur `annulé`, `409` sur un run déjà terminal). `DELETE /api/v1/runs/{id}` supprime un run non actif et ses artéfacts (`204`).
- Les résultats ne sont servis que pour un run `terminé` (`409 run_non_termine` sinon) : `GET .../metrics` renvoie les épisodes d'entraînement, les moyennes mobiles (fenêtre 50), le résumé sur la fenêtre finale (100 derniers épisodes ou tous), les métriques d'évaluation `reference`/`variante` pour les politiques `aleatoire` et apprise (`mean_steps_success` vaut `null` si aucune réussite), et les états visités. `GET .../policy?counter=k` renvoie la grille 5×5 avec les valeurs Q, les actions gloutonnes (`greedy_actions`, ex æquo inclus) et les états visités/non visités. `GET .../trajectory?scenario=&policy=&evaluation_seed=&start_index=` rejoue une épisode par `replay_episode` strictement identique à `evaluate_policy`, avec détail de chaque pas (`state`, `action`, `reward`, `next_state`, `terminated`, `truncated`, `blocked`, `transferred`). `GET .../export?format=json` renvoie le bundle complet (configuration, validation, entraînement, métriques, table Q) et `format=csv&artifact=journal|episodes|evaluation|evaluation_episodes` un CSV compatible avec les livrables du projet.

| Méthode | Route cible | Rôle |
|---|---|---|
| `GET` | `/api/v1/config/preset` | Renvoyer le préréglage « sujet » (grille 5×5, mode strict) |
| `POST` | `/api/v1/config/validate` | Valider une configuration et renvoyer `valid`, `errors`, `warnings`, `subject_compliant`, le mode et les distances BFS référence/variante |
| `POST` | `/api/v1/runs` | Créer et lancer un ou plusieurs runs à partir d'une configuration validée |
| `GET` | `/api/v1/runs` | Lister l'historique (filtres, pagination) |
| `GET` | `/api/v1/runs/{id}` | Détail, statut et progression d'un run (interrogé par polling en V1) |
| `POST` | `/api/v1/runs/{id}/cancel` | Demander l'annulation d'un run en cours |
| `GET` | `/api/v1/runs/{id}/metrics` | Courbes et métriques d'évaluation |
| `GET` | `/api/v1/runs/{id}/policy` | Politique gloutonne et/ou valeurs Q |
| `GET` | `/api/v1/runs/{id}/trajectory` | Trajectoire rejouable pour un départ et une graine |
| `GET` | `/api/v1/runs/{id}/export` | Export JSON/CSV compatible avec les livrables du projet |
| `DELETE` | `/api/v1/runs/{id}` | Supprimer un run et ses artéfacts |

La progression en temps réel utilise le **polling HTTP périodique** en V1 (`OQ-21` tranchée) : l'interface interroge le statut et la progression d'un run environ une fois par seconde. Les événements serveur (SSE) sont différés : ils ne seront envisagés que si l'expérience montre que le polling devient insuffisant.

Le déploiement cible est **local uniquement, conteneurisé avec Docker** (`OQ-22` tranchée), par exemple via Docker Compose : le backend et le frontend sont lancés sur la machine de l'utilisateur et les ports ne sont publiés que sur `127.0.0.1`.

## 9.5 Modèle de données indicatif

| Entité | Champs principaux |
|---|---|
| `Config` | dimensions fixes `5×5`, mode (`strict` / `libre`), murs, `A`, `B`, dépôt, départs, compteur, reset, récompenses, limite d'épisode |
| `Run` | `id`, date, nom, `config` (instantané), `algo_config` (`alpha`, `gamma`, `epsilon`, épisodes, graines), mode, statut, version moteur |
| `TrainingMetrics` | réussite et récompense par épisode, courbes lissées, longueur, epsilon par épisode |
| `Evaluation` | scénario, politique, graine d'entraînement, graine d'évaluation, départ, réussite, retour, nombre de pas |
| `Policy` | table Q ou politique gloutonne dérivée, politique aléatoire éventuelle |
| `Trajectory` | suite d'états, actions, récompenses, compteurs, événements `blocked`/`transferred`, drapeaux finaux |

## 9.6 Sécurité, limites et garde-fous

- Aucune exécution de code Python fourni par l'utilisateur ; seuls des paramètres numériques et des coordonnées sont acceptés.
- Grille fixe `5×5` (`OQ-19` tranchée) ; bornes explicites sur le nombre de murs, le compteur maximal, le nombre d'épisodes, le nombre de runs simultanés et la taille des artéfacts. Bornes appliquées par `conveyor_rl.lab_config` (P7.1, `D-30`) : `0–21` murs uniques, `1–4` départs (le mode strict en impose exactement `2`), `compteur.max` dans `1–10`, `initial` et resets dans `0..compteur.max`, récompenses entières dans `[-1000, 1000]`, `episode.max_pas` dans `1–1000`, actions cardinales fixes `["nord", "sud", "est", "ouest"]`.
- Validation systématique côté backend, même si le frontend valide déjà pour l'ergonomie. Aucune règle métier n'est dupliquée côté client. La validation structurelle (types, bornes, unicité, chevauchements) est toujours bloquante ; la conformité au sujet (`3` murs, `2` départs, récompenses additives imposées, compteur `2`, reset `2/1`, limite `50`, distances BFS `6–16` en référence et en variante) est bloquante en mode `strict` et produit des avertissements BFS en mode `libre`. En mode `libre`, `subject_compliant` vaut toujours `false` et le run est marqué « hors sujet ».
- Déploiement **local uniquement et conteneurisé avec Docker** (`OQ-22` tranchée) : ports publiés sur `127.0.0.1`, sans authentification ; toute exposition réseau ou multi-utilisateur est hors périmètre P7 et nécessiterait une décision d'architecture supplémentaire.

## 9.7 Découpage prévisionnel (phase P7, après rendu)

Ordre d'exécution : **P6 (clôture du projet principal) → P7.1 → P7.2 → P7.3 → P7.4 → P7.5**. Aucun développement frontend ne commence avant que le moteur partagé et le contrat API soient stabilisés.

| Phase P7 | Étape | Contenu | Critère de sortie |
|---|---|---|---|
| P7.0 | L0 — Cadrage | Valider ce document, `ADR-006`, `ADR-007` et les questions `OQ-19` à `OQ-23` — **fait le 30 décembre 2026** | Périmètre, pile et décisions validés |
| P7.1 | L1 — Moteur partagé | Extraire/encapsuler le moteur RL Python et ses tests (T1–T9 + tests unitaires) ; séparer validation structurelle et conformité sujet — **fait le 30 décembre 2026** : `conveyor_rl.engine`, `conveyor_rl.lab_config`, tests `test_lab_config`/`test_lab_architecture` | Moteur importable, non-régression sur les 192 tests et les vecteurs de référence (251 tests passants au total) |
| P7.2 | L2 — Contrats API et backend | Schémas Pydantic, OpenAPI, routes de configuration/validation et erreurs structurées avec messages utilisateur en français — **fait le 30 décembre 2026** : `lab/backend/app/{schemas,main}.py`, tests `test_lab_api.py` | Contrats OpenAPI testés (269 tests avec dépendances lab) ; frontend peut consommer l'API sans règle locale |
| P7.3 | L3 — Jobs asynchrones, persistance et résultats | Jobs annulables, statuts, SQLite + artéfacts JSON/NPZ/CSV, volumes Docker, endpoints métriques/politique/trajectoire/export — **fait le 30 décembre 2026** : `lab/backend/app/{errors,repository,execution,jobs,results,service}.py`, `schemas.py`/`main.py` (orchestration FastAPI mince), moteur enrichi (`greedy_actions`, `replay_episode`, callbacks d'annulation, `visited_states`), tests `test_lab_runs_api.py` + `test_evaluation.py` + garde-fou d'architecture des couches | Run relançable, historique durable après redémarrage, résultats conformes au moteur |
| P7.4 | L4–L6 — Frontend React | Éditeur de configuration, lanceur/progression par polling, historique/courbes, politique et rejeu pas à pas — **fait le 30 décembre 2026** : `lab/frontend/` (Vite + React + TypeScript), `src/api.ts` client unique `/api/v1`, vues `ConfigView`/`TrainingView`/`HistoryView`/`PolicyView`, composants grille/graphique/erreurs, tests Vitest + Testing Library (6 tests), garde-fou d'architecture frontend dans `tests/test_lab_architecture.py`, proxy Vite `/api` vers `127.0.0.1:8000` | Toutes les vues consomment uniquement l'API ; aucune règle du convoyeur ni Q-learning côté client |
| P7.5 | L7 — Recette | Tests E2E, lancement Docker local documenté, revue sécurité/performance, non-régression du projet principal — **fait le 30 décembre 2026** : `lab/backend/Dockerfile` (Python 3.12, utilisateur non root, `LAB_DATA_DIR=/app/lab/data`), `lab/frontend/Dockerfile` (build Vite + nginx, proxy `/api/` vers `backend:8000`), `lab/docker-compose.yml` (ports `127.0.0.1:8000` et `127.0.0.1:8080`, volume `lab-data`, healthcheck backend), `.dockerignore`, `lab/scripts/smoke_test.py` (E2E complet sur la stack), garde-fou d'architecture Docker dans `tests/test_lab_architecture.py`, documentation de lancement `lab/README.md` | Critères d'acceptation ci-dessous satisfaits |

## 9.8 Critères d'acceptation du laboratoire

1. Les quatre blocs (configuration, entraînement, analyse, visualisation) sont utilisables sans ligne de commande.
2. Une configuration modifiée est validée côté serveur et la grille se met à jour immédiatement.
3. Un run peut être lancé, suivi, annulé si nécessaire, puis retrouvé après rechargement de l'application.
4. Les résultats d'évaluation du laboratoire sur la configuration « sujet » reproduisent ceux du moteur de référence à graines égales.
5. Le rejeu d'une trajectoire correspond exactement aux transitions et récompenses du moteur backend.
6. Les tests unitaires, de contrat API et E2E passent ; le projet principal reste intact.
7. **Invariant frontend** : aucune règle de transition, de récompense, de BFS, de terminaison/troncature, d'évaluation ou de Q-learning n'est réimplémentée dans le frontend ; contrôle par revue de code et tests montrant que les vues ne consomment que l'API.
8. **Modes** : le mode strict (défaut) refuse toute configuration non conforme au sujet ; le mode libre accepte les configurations techniquement valides mais marque explicitement les runs « hors sujet » et renvoie les avertissements BFS.

## 9.9 Décisions de cadrage (`OQ-19` à `OQ-23`, tranchées le 30 décembre 2026)

- `OQ-19` : grille **fixe 5×5** dans le laboratoire ; pas de dimensions configurables.
- `OQ-20` : métadonnées et index dans SQLite ; artéfacts par run en fichiers JSON/NPZ/CSV ; schéma figé en L3 ; volumes Docker persistants.
- `OQ-21` : polling HTTP périodique en V1 (environ une requête par seconde) ; SSE différé tant que l'expérience ne le justifie pas.
- `OQ-22` : application locale uniquement, conteneurisée avec Docker (Docker Compose) ; ports publiés sur `127.0.0.1`, sans authentification ; multi-utilisateur hors périmètre P7.
- `OQ-23` : mode « sujet strict » par défaut (grille 5×5, 3 murs uniques, 2 départs solubles en 6–16 pas en référence et en variante, récompenses additives et limite de 50 pas imposées, validation backend bloquante) ; mode libre explicitement sélectionné et signalé « hors sujet » (contrôles techniques et avertissements BFS).
