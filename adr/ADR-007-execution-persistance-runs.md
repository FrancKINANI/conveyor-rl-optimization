# ADR-007 : Exécuter et persister les runs du laboratoire côté backend

- **Statut :** Accepté pour P7 le 30 décembre 2026 — implémenté en P7.3 (jobs annulables, SQLite `schema_version = 1` + artéfacts JSON/NPZ/CSV, reprise au redémarrage) ; volume Docker persistant et recette livrés en P7.5 (`lab/docker-compose.yml`, test de fumée E2E) ; `OQ-20` et `OQ-22` tranchées
- **Date :** 2026-12-21 (acceptation : 2026-12-30)

## Contexte

Le laboratoire RL doit conserver l'historique des entraînements, tracer les courbes, comparer des runs, afficher les politiques et rejouer des trajectoires sans ré-entraîner. Chaque run doit rester reproductible et auditable : configuration complète, hyperparamètres, graines, version du moteur, métriques et table Q.

Un stockage dans le navigateur (`localStorage`) est insuffisant : capacité limitée, tables Q volumineuses, pas de partage entre clients, risque de perte et absence de garantie d'intégrité. Il faut donc définir où et comment les runs sont exécutés et conservés.

## Décision

Placer l'exécution et la persistance des runs **côté backend Python** :

- Chaque demande de run crée un identifiant unique et un **instantané immuable** de la configuration, des paramètres d'algorithme et des graines.
- Un cycle de vie explicite est associé à chaque run : `en attente`, `en cours`, `terminé`, `échoué`, `annulé`.
- Les métadonnées et l'index de l'historique sont stockés dans SQLite ; les artéfacts volumineux (table Q, politique, journal de transitions, trajectoires, résultats d'évaluation) sont stockés dans des fichiers JSON/NPZ/CSV dédiés au run (`OQ-20` tranchée). En déploiement Docker local, SQLite et artéfacts sont montés sur des volumes persistants afin de survivre au redémarrage des conteneurs.
- Aucune exécution de code utilisateur : seuls des paramètres validés sont acceptés ; des bornes limitent le nombre de murs, le compteur maximal, les épisodes, les runs simultanés et la taille des artéfacts (grille fixe 5×5, `OQ-19` tranchée).
- Les formats de fichiers et le schéma de base sont figés en phase L3 ; toute évolution devra préserver la lecture des runs existants ou prévoir une migration. Le déploiement est local uniquement et conteneurisé avec Docker (`OQ-22` tranchée) : ports publiés sur `127.0.0.1`, sans authentification ni multi-utilisateur.

**Mise en œuvre P7.3 (`lab/backend/app/{repository,execution,jobs,results,service,errors,main}.py`, `D-32`) :**

- Séparation des couches : `RunRepository` (`repository.py`) possède SQLite et les artéfacts ; `RunExecutionService` (`execution.py`) exécute entraînement/évaluation et persiste via le repository ; `JobManager` (`jobs.py`) gère file, statuts, progression et annulation ; `RunResultService` (`results.py`) sert métriques, politique, trajectoire, export et contrôle d'intégrité ; `RunService` (`service.py`) orchestre validation, création, annulation et suppression ; `main.py` reste un adaptateur FastAPI mince. Seul `main.py` importe FastAPI/Starlette (garde-fou dans `tests/test_lab_architecture.py`).
- Répertoire de données `lab/data/` par défaut, surchargeable par `LAB_DATA_DIR` ; base `lab.sqlite3` (`meta.schema_version = 1`, table `runs`) et répertoire `runs/<id>/`.
- Artéfacts par run : `config.json` (configuration + validation), `training.json`, `q_table.npy`, `episodes.csv`, `transitions.csv` (journal 9 colonnes compatible projet), `evaluation_episodes.csv`, `evaluation_metrics.csv`, `metrics.json`, écrits de façon atomique.
- Exécution en `ThreadPoolExecutor` borné (`2` workers, `12` runs actifs max) ; progression mise à jour par callback `on_episode` ; annulation coopérative par `cancel_check` → `TrainingCancelled`, artéfacts partiels supprimés, statut `annulé`.
- Au démarrage, `RunRepository.recover_interrupted_runs` marque `échoué` les runs `en attente` ou `en cours` (message d'interruption) et supprime leurs artéfacts partiels ; un run terminal reste consultable et exportable après réinstanciation de l'application.

## Conséquences

Positives :
- Historique durable, consultable et rejouable sans ré-entraînement.
- Reproductibilité et audit facilités par l'instantané de configuration et la version du moteur.
- Le frontend reste léger : il ne manipule que des résumés et des séries demandées à l'API.
- Possibilité d'exporter les artéfacts dans des formats compatibles avec les livrables du projet (JSON, CSV).

Compromis et coûts :
- Gestion de la concurrence, de l'annulation et du nettoyage des artéfacts à prévoir.
- Sauvegarde et migration de la base et des fichiers nécessaires.
- Limites de stockage à définir (rétention des runs, purge manuelle).

## Alternatives écartées pour la cible

- **Stockage navigateur uniquement** : capacité et fiabilité insuffisantes pour les tables Q et l'historique.
- **Fichiers JSON uniquement** : simple, mais l'indexation, le filtrage et la concurrence deviennent fragiles dès que l'historique grandit.
- **Base externe lourde (PostgreSQL, etc.)** : surdimensionnée pour un laboratoire local uniquement (Docker, mono-utilisateur) à ce stade.
