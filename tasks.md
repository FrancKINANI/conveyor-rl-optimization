# Tâches

**Projet :** conveyor-rl-optimization
**Statut :** phases P0 à P6 terminées ; spécification alignée sur `subject.xlsx` ; environnement, agent Q-learning, évaluation, journal, runs expérimentaux, rapport, notebook et démonstration livrés (portes A à D franches) ; rendu final P6 clôturé le 30 décembre 2026
**Date :** 2026-12-30

**Légende**
- Priorité : **P0** bloquant, **P1** important, **P2** souhaitable.
- Statut : `À faire`, `En cours`, `Fait`, `Bloqué`.
- Les identifiants `FR-xx`, `NFR-xx`, `OQ-xx` renvoient aux documents `docs/`.

> Les phases P0 à P6 sont terminées : spécification, environnement, agent Q-learning, harnais d'évaluation, journal, expériences principales/robustesse, rapport court, notebook exécutable et démonstration rejouable sont livrés et testés (portes A à D franches, validation technique acquise). Le commit `6da4b1d` et le commit de clôture documentaire ont été poussés sur `origin/main`. Le cahier des charges est finalisé ; les champs administratifs non communiqués y sont explicités. La phase P7 peut démarrer dans l'ordre P7.1 → P7.5.

---

## P0 — Vérification de l'énoncé (bloquant)

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P0-01 | Lire `subject.xlsx` et transcrire grille, murs, départs, `A`, `B`, dépôt (`OQ-01`) | — | P0 | Fait | Classeur lu (zip/XML) ; contraintes `H7` transcrites, coordonnées choisies et documentées dans `docs/04` et `open-questions.md` |
| P0-02 | Transcrire les récompenses : pas, bloqué, réussite, échec (`OQ-02`, `OQ-03`, `OQ-04`) | — | P0 | Fait | `H9` : convention additive `−1`, `−3`, `+20`, `−20` ; valeurs effectives et formule dans `docs/02` §2.3, `docs/03` §3.6, config avec `convention: additive` |
| P0-03 | Transcrire temporisation initiale, reset, ordre des événements, décrément sur blocage (`OQ-05` à `OQ-08`) | — | P0 | Fait | `C2`, `D2`, `E2`, `F2`, `H10` transcrits ; table de vérité `docs/04` §4.5 ; compteur initial `0` signalé comme choix de conception (`OQ-05`) |
| P0-04 | Transcrire décroissance epsilon, nombre d'épisodes d'éval, sélection du départ, limite 50 pas, contrainte 6–16, actions bloquées non masquées, déterminisme (`OQ-09` à `OQ-16`) | — | P0 | Fait | `H7`–`H16` transcrits ; interpolation linéaire et tirage uniforme des départs signalés comme choix de conception (`OQ-09`, `OQ-11`) ; départage aléatoire des ex æquo retenu en entraînement et en évaluation (`OQ-16` résolu) |
| P0-05 | Mettre à jour `docs/open-questions.md` : statut, source et preuve pour chaque `OQ` | P0-01..04 | P0 | Fait | `OQ-01` à `OQ-18` renseignées ; `OQ-05/09/16/17/18` tranchés et documentés, preuves mises à jour |
| P0-06 | Réconcilier la spécification avec le classeur et lever les contradictions internes | P0-01..04 | P0 | Fait | Convention additive explicite, table 75×4, 4 actions sans masquage, protocole principale/robustesse/extension ; réserve documentée : `−20` non déclenché ; tests unitaires d'environnement écrits en P2 |
| P0-07 | Geler la spécification (supprimer les « à déterminer ») | P0-05, P0-06 | P0 | Fait | Docs 02–04 : règles confirmées sourcées (`subject.xlsx`) et choix de conception distingués ; seuls points ouverts listés dans `open-questions.md` |

---

## P1 — Spécification et configuration

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P1-01 | Finaliser le MDP : états, actions, transition, récompense, `gamma`, fins d'épisode | P0-07 | P0 | Fait | `docs/03-problem-formalization.md` cohérent |
| P1-02 | Spécifier `config/config_grille.json` : grille, cases, récompenses, limites, hyperparamètres | P0-07 | P0 | Fait | Contenu et clés spécifiés dans `docs/04` §4.3 et `docs/05` §5.2 ; fichier créé en P2-01 |
| P1-03 | Valider les contrats `reset`/`step` et les cas limites | P0-07 | P0 | Fait | `docs/04-environment-specification.md` §4.4–4.8 |
| P1-04 | Mettre à jour les ADR si une décision change | P0-07 | P1 | Fait | `ADR-002` (75×4, 66/27 atteignables, 4 actions), `ADR-003` (ε, départage, 4 actions), `ADR-004` (graines 11/22/33 et 101–200, flux séparés dont départage en évaluation) |
| P1-05 | Mettre à jour la matrice de traçabilité | P1-01..04 | P1 | Fait | `docs/traceability-matrix.md` : exigence → conception → vérification prévue |
| P1-06 | Produire les diagrammes Archify (architecture, règle de transition, pipeline, cycle de vie) | P1-01, P1-03 | P1 | Fait | `docs/diagrammes/` ; sources épinglées et contrôles Archify passés |
| P1-07 | Documenter la justification de tous les choix (algorithmes, modélisation, protocole, architecture) | P1-01..06 | P1 | Fait | `docs/10-justification-des-choix.md` (`D-01` à `D-31`, dont `D-27` à `D-31` pour le laboratoire) et `adr/ADR-001` approfondi (options, critères, limites, conditions de réexamen) |

---

## P2 — Environnement

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P2-01 | Créer `config/config_grille.json` conforme à `docs/04` §4.3 | P1-02 | P0 | Fait | JSON valide, valeurs conformes au classeur et aux choix documentés |
| P2-02 | Implémenter la fonction de transition pure dans `src/conveyor_rl/transition.py` (blocage, transfert, décrément) | P1-01, P2-01 | P0 | Fait | `TransitionResult` pur ; récompenses et géométrie lues depuis la configuration ; testé par `tests/test_transition.py` |
| P2-03 | Implémenter `src/conveyor_rl/environment.py` : espaces, `reset`, `step`, `info` | P2-02 | P0 | Fait | `ConveyorGridEnv` conforme à Gymnasium ; `check_env` passe (`tests/test_environment.py`) |
| P2-04 | Implémenter le rendu textuel dans `src/conveyor_rl/visualization.py` | P2-03 | P2 | Fait | `render_grid` avec légende testé (`tests/test_visualization.py`) |
| P2-05 | Tests de transition dans `tests/test_transition.py` : entrée sur `A` à compteur 0/1/2, décrément, blocage | P2-02 | P0 | Fait | T1–T7 ; décrément lors d'un pas bloqué avec `c > 0`, quatre bords et récompenses config-driven couverts |
| P2-06 | Tests de fin d'épisode dans `tests/test_environment.py` : réussite, réussite au 50ᵉ pas, troncature, contrat Gymnasium | P2-03 | P0 | Fait | T6–T9 côté environnement, exclusivité `terminated`/`truncated`, `check_env` et sélection reproductible des départs couverts |
| P2-07 | Tests de configuration et BFS dans `tests/test_config.py` et `tests/test_bfs.py` : 5×5, 3 murs, 2 départs, solubilité en 6–16 pas | P2-01 | P0 | Fait | `tests/test_config.py` couvre dimensions, murs, cases spéciales et bornes ; `tests/test_bfs.py` vérifie 27/22 états atteignables et distances 6/7 et 12/7 |
| P2-08 | Valider la Porte A | P2-05..07 | P0 | Fait | 192 tests passent (`pytest -q`, état du 30 décembre 2026), couvrant notamment `test_config`, `test_state`, `test_transition`, `test_bfs`, `test_environment` |

---

## P3 — Agent Q-learning

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P3-01 | Table Q `(75 × 4)` initialisée à zéro dans `src/conveyor_rl/agent.py` | P1-01 | P0 | Fait | `create_q_table` ; dimensions, zéros et lignes de murs inchangées vérifiées (`tests/test_agent.py`) |
| P3-02 | Politique epsilon-greedy avec départage aléatoire des égalités en entraînement et en évaluation | P3-01 | P0 | Fait | `greedy_action` / `epsilon_greedy_action` ; distribution uniforme des 4 actions et des ex æquo testée |
| P3-03 | Deux calendriers : epsilon fixe 0,20 et décroissant 1,00 → 0,05 | P3-02 | P0 | Fait | `epsilon_at` ; modes `fixe` et `decroissant`, bornes exactes `eps(0)=1.00`, `eps(1499)=0.05` testées |
| P3-04 | Mise à jour Q avec distinction `terminated` / `truncated` | P3-01 | P0 | Fait | `q_learning_target` et `update_q` ; cibles non terminale, terminale et tronquée vérifiées à la main |
| P3-05 | Boucle d'entraînement dans `src/conveyor_rl/training.py` : 1 500 épisodes, graines 11/22/33, flux aléatoires séparés | P3-02..04 | P0 | Fait | `train_q` ; 6 runs produits et rejoués à l'identique ; journal des 5 premiers/derniers épisodes |
| P3-06 | Tests unitaires Q-learning dans `tests/test_agent.py` : mise à jour, glouton, égalités (entraînement et évaluation), exploration, reproductibilité | P3-04 | P0 | Fait | Tests passants ; rejeu complet des transitions journalisées ; flux dédié `20000 + graine` testé dans `tests/test_evaluation.py` |
| P3-07 | Valider la Porte B | P3-06 | P0 | Fait | Mises à jour Q numériques conformes ; 192 tests passent (`pytest -q`, état du 30 décembre 2026), dont les tests d'intégration du harnais |

---

## P4 — Expériences

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P4-01 | Lancer les runs d'entraînement : 2 configs × 3 graines × 1 500 épisodes | P3-07 | P0 | Fait | `experiments/run_experiments.py` ; 6 tables Q `.npy` et 6 CSV d'épisodes dans `experiments/runs/` |
| P4-02 | Évaluer 3 politiques × 2 scénarios, 100 épisodes/graine, graines 101–200, départs identiques, flux séparé | P4-01 | P0 | Fait | 1 800 épisodes dans `results/tables/evaluation_episodes.csv` ; départs identiques vérifiés par test |
| P4-03 | Calculer les métriques : taux de réussite, récompense moyenne, pas moyens parmi réussites | P4-02 | P0 | Fait | `results/tables/evaluation_metrics.csv`, `evaluation_summary.csv`, `synthese_evaluation.md` |
| P4-04 | Produire la courbe d'apprentissage et le tableau comparatif | P4-01 | P0 | Fait | `results/figures/courbe_apprentissage.png`, `comparaison_evaluation.png`, tableaux `results/tables/` |
| P4-05 | Expliquer un échec pas à pas (trajectoire annotée) | P4-02 | P1 | Fait | `results/tables/trajectoire_echec_variante.md` : boucle `B ↔ (4,1) → A → B` avec 24 transferts en 50 pas |
| P4-06 | Interpréter l'effet de la variante et vérifier la solubilité (`reset 2 → 1`) | P4-02 | P0 | Fait | `results/tables/analyse_variante.md` : 0/306 réussites apprises depuis `S0`, 22 transferts moyens ; BFS 12/7 ; aucun détour appris |
| P4-07 | Produire et contrôler le journal de transitions CSV : colonnes, plages, complétude, clé unique, rejeu | P4-01 | P0 | Fait | `results/logs/journal_transitions.csv` : 1 676 lignes, 60 épisodes, 6 runs ; validation complète dans `journal_validation.json` |
| P4-08 | Rejouer l'ensemble des runs et vérifier la reproductibilité | P4-01..07 | P0 | Fait | Pipeline relancé dans un répertoire temporaire ; tous les artefacts identiques |
| P4-09 | Valider la Porte C | P4-08 | P0 | Fait | 6 runs, 2 scénarios, 1 800 épisodes d'évaluation, journal contrôlé et reproductible |
| P4-10 | Exécuter l'extension de ré-entraînement sur la variante | P4-09 | P1 | Fait | 3 runs `decroissant` sur `reset = 1` (`experiments/runs/extension_variante/`) ; 300 épisodes ; `100 %`, `+10,45`, `9,55` pas ; `results/tables/extension_variante*` |
| P4-11 | Mesurer la sensibilité au compteur initial `0/1/2` | P4-09 | P2 | Fait | `results/tables/sensibilite_compteur_initial*` ; distances BFS `6/7` et `12/7` inchangées ; états atteignables `27/28/32` et `22/24/28` ; tests `tests/test_bfs.py`, `tests/test_experiments.py` |

---

## P5 — Rapport et soutenance

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P5-01 | Rédiger le rapport court (10 sections) | P4-09 | P0 | Fait | `rapport.md` : 10 sections, résultats mesurés et limites |
| P5-02 | Préparer la démonstration : grille, épisode tracé, transfert, `A` refusé, mise à jour Q, trajectoire gloutonne, comparaison | P4-09 | P0 | Fait | `scripts/demo.py` couvre les 6 volets |
| P5-03 | Préparer les réponses aux questions de soutenance | P5-01 | P1 | Fait | Fiche argumentée `docs/08` §8.4 |
| P5-04 | Rejouer la démonstration de bout en bout | P5-02 | P0 | Fait | `scripts/demo.py` exécuté sans erreur ; notebook exécuté par `nbconvert` |
| P5-05 | Valider la Porte D | P5-01..04 | P0 | Fait | Conclusions étayées par les runs, limites énoncées |

---

## P6 — Relecture et rendu

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P6-01 | Vérifier dépendances, versions et commande d'exécution | P4-08 | P0 | Fait | Dépendances `pyproject.toml` (`numpy`, `pandas`, `matplotlib`, `gymnasium`, `pytest` en dev) ; pipeline, démo, notebook et tests exécutés avec `uv` |
| P6-02 | Vérifier README, liens et carte documentaire | P5-05 | P1 | Fait | README, rapport, docs et liens relatifs contrôlés |
| P6-03 | Vérifier reproductibilité et propreté du dépôt | P4-08 | P0 | Fait | Reproductibilité vérifiée (artefacts identiques) ; commit `6da4b1d` poussé ; documentaire P6 synchronisé, testé et poussé sur `origin/main` le 30 décembre 2026 |
| P6-04 | Rendu final | Toutes | P0 | Fait | Rendu final clôturé le 30 décembre 2026 : validation finale, cahier des charges finalisé et livré ; champs administratifs non communiqués explicités ; portes A à D franchies |

---

## P7 — Laboratoire RL interactif (extension future, après rendu)

> Conception de référence : `docs/09-laboratoire-rl.md`, `adr/ADR-006`, `adr/ADR-007`. Les décisions de cadrage (`OQ-19` à `OQ-23`) sont prises et P6 est clôturé ; l'implémentation P7-02 à P7-10 démarre après P6-04. Ordre imposé : **P7.1 moteur partagé → P7.2 contrats API/backend → P7.3 jobs/persistance → P7.4 frontend React → P7.5 recette** ; le frontend ne démarre qu'après stabilisation du moteur et du contrat API. **État au 30 décembre 2026 : P7.1 à P7.5 livrés (phase P7 terminée).**

| ID | Sous-phase | Tâche | Contrat et critère de validation | Dépend de | Priorité | Statut |
|---|---|---|---|---|---|---|
| P7-01 | P7.0 | Valider `docs/09` et les ADR-006/007 ; trancher `OQ-19` à `OQ-23` (grille fixe 5×5, persistance, progression, Docker local, modes sujet/libre) | `OQ-19` à `OQ-23` tranchées dans `open-questions.md` ; ADR-006/007 acceptés pour P7 ; `docs/09`, `docs/10` (`D-27` à `D-29`) et `tasks.md` mis à jour ; P6-04 clôturé le 30 décembre 2026 | — | P1 | Fait |
| P7-02 | P7.1 | Extraire/encapsuler le moteur RL Python partagé (transition, environnement, Q-learning, entraînement, évaluation, BFS) ; séparer validation structurelle et conformité sujet | **Contrat** : import unique depuis le paquet partagé, aucune copie ni réimplémentation dans `lab/` ; signatures pures et sorties inchangées ; validation structurelle + conformité sujet (`strict`/`libre`). **Critère** : moteur importable et testé ; 192 tests + vecteurs T1–T9 + sorties de référence identiques. **Fait le 30 décembre 2026** : `conveyor_rl.engine` (import unique), `conveyor_rl.lab_config` (validation structurelle bornée + conformité sujet `strict`/`libre` + distances BFS), `lab/README.md`, tests `test_lab_config.py` et `test_lab_architecture.py` ; 251 tests passants dont les 192 existants | P7-01, P6-04 | P0 | Fait |
| P7-03 | P7.2 | Backend FastAPI : schémas Pydantic, OpenAPI `/api/v1`, routes `config/preset` et `config/validate`, erreurs structurées | **Contrat** : grille 5×5 fixe ; `valid`, `errors`, `warnings`, `subject_compliant`, mode et distances BFS référence/variante ; refus en strict vs avertissements en libre ; erreurs `{code, champ, message}`. **Critère** : contrats OpenAPI testés (bornes, chevauchements, insolubilité, `6–16`, modes) ; aucune règle métier côté client. **Fait le 30 décembre 2026** : `lab/backend/app/schemas.py`, `lab/backend/app/main.py`, `lab/backend/requirements.txt`, tests `test_lab_api.py` (17 tests : OpenAPI, preset, validate strict/libre, erreurs structurées 404/405/422/JSON) ; 269 tests passants avec dépendances lab (`fastapi`, `httpx`), 252 + 1 skip sans ; lancement uvicorn vérifié (`PYTHONPATH=src`, `127.0.0.1`) | P7-02 | P0 | Fait |
| P7-04 | P7.3 | Jobs asynchrones et persistance : création, statuts, progression, annulation, SQLite + artéfacts JSON/NPZ/CSV, volumes Docker | **Contrat** : snapshot immuable configuration + mode + graines + version moteur ; états `en attente`, `en cours`, `terminé`, `échoué`, `annulé` ; progression lisible via `GET /api/v1/runs/{id}` (polling ~1 s) ; annulation ; schéma figé en L3. **Critère** : run relançable, annulation effective, historique et artéfacts durables après redémarrage. **Fait le 30 décembre 2026** : couches séparées (`D-32`) — `lab/backend/app/repository.py` (`RunRepository` : SQLite `schema_version = 1`, artéfacts atomiques par run, reprise/nettoyage), `execution.py` (`RunExecutionService`), `jobs.py` (`JobManager` : `ThreadPoolExecutor` borné, annulation coopérative via callbacks moteur, progression, nettoyage des artéfacts partiels), `service.py` (`RunService`), `errors.py`, `main.py` réduit à l'adaptateur FastAPI ; schémas `TrainingPayload`/runs et routes `POST/GET /api/v1/runs`, `GET/DELETE /api/v1/runs/{id}`, `POST .../cancel` ; `LAB_DATA_DIR` ; `.gitignore` (`lab/data/`) ; garde-fou d'architecture des couches | P7-03 | P0 | Fait |
| P7-05 | P7.3 | Endpoints résultats : métriques, courbes, politique gloutonne, trajectoire rejouable, export JSON/CSV | **Contrat** : réponses Pydantic/OpenAPI ; trajectoire déterministe pour un départ et une graine donnés ; métriques, politique et trajectoire calculées par le moteur. **Critère** : contrats testés ; résultats strictement conformes au moteur de référence sur la configuration sujet. **Fait le 30 décembre 2026** : `/metrics` (courbes, moyennes mobiles 50, fenêtre finale 100, évaluation référence/variante, `visited_states`), `/policy` (`greedy_actions`), `/trajectory` (`replay_episode`, strictement identique à `evaluate_policy`, `decode_state`), `/export` JSON + CSV (`journal`, `episodes`, `evaluation`, `evaluation_episodes`), logique dans `lab/backend/app/results.py` (`RunResultService`) ; moteur enrichi (`greedy_actions`, `replay_episode`, callbacks `on_episode`/`cancel_check`, `TrainingCancelled`, `visited_states`) ; tests `test_lab_runs_api.py` (19 tests : jobs, intégrité, redémarrage, reproductibilité) et `test_evaluation.py` | P7-04 | P0 | Fait |
| P7-06 | P7.4 | Frontend React : coquille applicative, éditeur de grille 5×5 et paramètres, préréglage sujet, validation via API | **Contrat** : consommation exclusive de `/api/v1/config/preset` et `/api/v1/config/validate` ; aucun calcul de transition, récompense, BFS, évaluation ou Q-learning côté client. **Critère** : grille rendue en moins de 100 ms depuis la réponse API ; erreurs/avertissements serveur affichés ; revue de code + test d'architecture. **Fait le 30 décembre 2026** : `lab/frontend/` (Vite + React + TypeScript), `src/api.ts` (client HTTP unique `/api/v1`), `src/types.ts`, `App.tsx` (onglets Configuration/Entraînement/Historique/Politique), `ConfigView.tsx` (grille 5×5 éditable par outils, paramètres, préréglage sujet, validation serveur debouncée, erreurs/avertissements/distances BFS), composants `GridView`/`LineChart`/`ErrorList`, styles responsive ; proxy Vite `/api` vers `127.0.0.1:8000` | P7-03 | P0 | Fait |
| P7-07 | P7.4 | Frontend React : lanceur d'entraînement paramétrable et suivi de progression par polling | **Contrat** : création via `POST /api/v1/runs`, polling ~1 s de `GET /api/v1/runs/{id}`, annulation via `POST /api/v1/runs/{id}/cancel`. **Critère** : lancement, progression, annulation et états visibles sans bloquer l'interface ; aucune logique d'entraînement côté client. **Fait le 30 décembre 2026** : `TrainingView.tsx` (alpha, gamma, épisodes, modes d'exploration, graines d'entraînement/évaluation avec plages, epsilons, nom optionnel), création multi-runs, reprise des runs actifs au montage, polling 1 s, barre de progression, statuts, annulation, erreurs structurées ; validation bloquante si configuration invalide ; test Vitest lancement/progression/annulation | P7-04, P7-06 | P0 | Fait |
| P7-08 | P7.4 | Frontend React : historique, filtres, courbes d'apprentissage et métriques comparatives | **Contrat** : consommation de `GET /api/v1/runs` et `GET /api/v1/runs/{id}/metrics` sans ré-entraînement. **Critère** : runs passés consultables, filtrés et comparables ; aucune reconstruction locale des métriques ou courbes. **Fait le 30 décembre 2026** : `HistoryView.tsx` (filtres statut/mode/exploration/graine, pagination, sélection d'un run, détail, hyperparamètres, courbes SVG des moyennes mobiles d'entraînement, tableau d'évaluation référence/variante × politiques, liens d'export JSON et CSV `journal`/`episodes`/`evaluation`/`evaluation_episodes`, suppression), `LineChart.tsx` passif | P7-05, P7-06 | P0 | Fait |
| P7-09 | P7.4 | Frontend React : visualisation de la politique et rejeu pas à pas des trajectoires | **Contrat** : politique/valeurs Q via `GET /api/v1/runs/{id}/policy`, trajectoire via `GET /api/v1/runs/{id}/trajectory` ; affichage passif. **Critère** : politique par compteur, compteur courant, événements et contrôles de lecture conformes au backend ; aucune règle recalculée côté client. **Fait le 30 décembre 2026** : `PolicyView.tsx` (sélecteur de run terminé, politique gloutonne par compteur 0..max, valeurs Q optionnelles, états visités/non visités, rejeu scénario/politique/graine/départ, lecture/pause, pas précédent/suivant, réinitialisation, vitesse, position/compteur/dernière action/récompense, événements `blocked`/`transferred`/`terminated`/`truncated`, table des pas) ; tests Vitest `App.test.tsx` (6 tests frontend au total) ; garde-fou d'architecture frontend dans `tests/test_lab_architecture.py` (client `api.ts` unique, pas de `fetch` ni de route en dur dans les vues, pas de redéfinition des fonctions moteur) | P7-05, P7-06 | P0 | Fait |
| P7-10 | P7.5 | Recette du laboratoire : tests E2E, Docker Compose local, documentation de lancement, revue sécurité/performance, non-régression | **Contrat** : E2E démontrant que toutes les vues consomment uniquement l'API ; ports publiés sur `127.0.0.1` ; volumes persistants ; invariant frontend contrôlé. **Critère** : critères `docs/09` §9.8 satisfaits ; tests projet + lab passent ; projet principal intact. **Fait le 30 décembre 2026** : `lab/backend/Dockerfile`, `lab/frontend/Dockerfile` + `nginx.conf`, `lab/docker-compose.yml` (ports `127.0.0.1:8000`/`8080`, volume `lab-data` sur `/app/lab/data`, healthcheck, `network: host` au build), `.dockerignore`, `lab/scripts/smoke_test.py` (E2E complet sur la stack conteneurisée), garde-fou d'architecture Docker dans `tests/test_lab_architecture.py`, documentation de lancement `lab/README.md` ; vérifié : stack saine, test de fumée réussi, persistance d'un run après redémarrage du backend, 294 tests Python avec dépendances lab / 258 passants + 2 skips sans, 6 tests Vitest, build Vite | P7-04..P7-09 | P0 | Fait |

---

## Prochaines actions immédiates

1. Phase P7 clôturée (P7.1 à P7.5 livrés) : aucun travail obligatoire restant.
2. Maintenir l'invariant : le frontend ne réimplémente jamais les règles du convoyeur ni le Q-learning ; consommation exclusive de `/api/v1` (garde-fou `tests/test_lab_architecture.py` et tests Vitest).
