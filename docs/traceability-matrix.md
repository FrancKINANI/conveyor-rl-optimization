# Matrice de traçabilité des exigences

Chaque exigence de `docs/02-requirements.md` et `docs/cahier-des-charges.md` est reliée à une conception et à une vérification concrète. Les tests `T1`–`T9` et les contrôles de configuration/journal sont définis dans `docs/07-validation-plan.md` ; ils sont couverts progressivement par `tests/` et la colonne statut reflète l'avancement réel.

Les décisions et leurs alternatives sont justifiées dans `docs/10-justification-des-choix.md` et les ADR (`adr/`).

| Exigence | Conception / source | Vérification prévue | Statut |
|---|---|---|---|
| FR-01 grille 5×5 | `docs/04` §4.1 ; `config.grille.n` | `tests/test_config.py`, `tests/test_bfs.py`, rendu textuel (`tests/test_visualization.py`) | Fait |
| FR-02 trois murs | `docs/04` §4.1–4.2 ; `config.grille.murs` | Test de configuration (`tests/test_config.py`) | Fait |
| FR-03 deux départs, 6–16 pas | `docs/04` §4.1–4.2 ; `config.grille.departs` | Deux départs testés (`tests/test_config.py`) ; BFS 6/7 et 12/7 (`tests/test_bfs.py`) | Fait |
| FR-04 `A`, `B`, `D` | `docs/04` §4.1–4.2 ; `config.grille` | Test de distinction et de bornes des cases (`tests/test_config.py`) | Fait |
| FR-05 quatre actions, aucune exclue | `docs/03` §3.4 ; `action_space = Discrete(4)` | `T7` (`tests/test_transition.py`) ; exploration uniforme sur les 4 actions (`tests/test_agent.py`) | Fait |
| FR-06 état encodé 75 valeurs, table 75×4 | `docs/03` §3.3 ; `docs/05` §5.1 ; `src/conveyor_rl/state.py`, `agent.py` | Encodage/décodage (`tests/test_state.py`) ; initialisation `Q` `(75, 4)` (`tests/test_agent.py`) | Fait |
| FR-07 transfert `A → B` si compteur 0, reset 2 | `docs/03` §3.5 ; `docs/04` §4.5 ; `transition` | `T1` : `(B, 2)`, `transferred=True`, `r=−1` (`tests/test_transition.py`) | Fait |
| FR-08 décrément sans transfert, y compris bloqué | `docs/03` §3.5 ; `docs/04` §4.5 | `T4` + décrément sur blocage avec `c > 0` (`tests/test_transition.py`) | Fait |
| FR-09 entrée sur `A` avec compteur > 0 | `docs/04` §4.5 | `T2` et `T3` (`tests/test_transition.py`) | Fait |
| FR-10 API Gymnasium | `docs/04` §4.4–4.5 ; `ConveyorGridEnv` | `T6`–`T9`, `check_env` et sélection reproductible des départs (`tests/test_environment.py`) | Fait |
| FR-11 action bloquée `−4`, pas consommé | `docs/04` §4.5 | `T7` et quatre bords (`tests/test_transition.py`) ; pas consommé (`tests/test_environment.py`) | Fait |
| FR-12 récompenses additives `−1, −3, +20, −20` | `docs/02` §2.3 ; `docs/03` §3.6 ; `config.recompenses` + `convention` | `T6` (`−len + 20`), `T7` (`−4`), réussite (`+19`), non-application de `−20` (`tests/test_transition.py`, `tests/test_environment.py`) ; rejeu du journal (`tests/test_evaluation.py`) | Fait |
| FR-13 terminaison / troncature, réussite au 50ᵉ pas | `docs/04` §4.6 | `T8`, `T9` et exclusivité (`tests/test_environment.py`) | Fait |
| FR-14 Q-learning shape, hyperparamètres, graines | `docs/05` §5.1–5.2 ; `config.q_learning` | Initialisation, mises à jour (`tests/test_agent.py`) ; 6 runs `(mode, graine)` dans `experiments/runs/` | Fait |
| FR-15 ε fixe / décroissant, départage aléatoire (entraînement et évaluation) | `docs/05` §5.3–5.4 ; `adr/ADR-003` | Formule ε et distribution (`tests/test_agent.py`) ; flux dédié `20000 + graine` (`tests/test_evaluation.py`) | Fait |
| FR-16 Q update terminaison vs troncature | `docs/03` §3.7 ; `docs/05` §5.6 | Tests numériques terminal, non terminal et tronqué (`tests/test_agent.py`) | Fait |
| FR-17 évaluation 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines 101–200, mêmes départs | `docs/06` §6.4 ; `config.evaluation.graines` | Égalité des départs et reproductibilité (`tests/test_evaluation.py`) ; 1 800 épisodes dans `results/tables/evaluation_episodes.csv` | Fait |
| FR-18 variante reset 2→1, réévaluation figée, solution possible | `docs/03` §3.5 ; `docs/04` §4.2 ; `docs/06` §6.2 | `T5` (`tests/test_transition.py`), BFS 12/7 (`tests/test_bfs.py`), réévaluation figée (`tests/test_evaluation.py`, `results/tables/analyse_variante.md`) | Fait |
| FR-19 métriques et tableau par scénario | `docs/06` §6.5 ; `summarize` | Agrégats (`tests/test_evaluation.py`) ; `results/tables/evaluation_metrics.csv`, `evaluation_summary.csv`, `synthese_evaluation.md` | Fait |
| FR-20 journal CSV et contrôles | `docs/06` §6.6 | Tests des colonnes, plages, unicité, continuité, rejeu et indicateur final (`tests/test_evaluation.py`) ; `results/logs/journal_validation.json` | Fait |
| FR-21 livrables et commandes | `rapport.md` ; `README.md` ; `docs/08` | Notebook exécuté (`notebooks/projet_convoyeur_rl.ipynb`), 192 tests, artefacts principaux + `extension_variante*` et `sensibilite_compteur_initial*` présents, commandes documentées | Fait |
| FR-22 démonstration trajectoire + Q update | `docs/08` §8.3–8.4 ; `scripts/demo.py` | Script de démonstration rejoué ; mise à jour Q calculée à la main (`tests/test_agent.py`, `scripts/demo.py`) | Fait |
| NFR-01 déterminisme | `docs/03` §3.2 ; `transition` pure | `T1`–`T9` et test de déterminisme (`tests/test_transition.py`, `tests/test_environment.py`) | Fait |
| NFR-02 reproductibilité | `docs/06` §6.3 | Répétition à graines égales (`tests/test_agent.py`, `tests/test_evaluation.py`) ; pipeline complet (principal, robustesse, extension, sensibilité) rejoué à l'identique (`tests/test_experiments.py`, P4-08) | Fait |
| NFR-03 séparation environnement / agent | `docs/05` §5.7 ; `adr/ADR-005` | Modules séparés `transition`, `environment`, `agent`, `training`, `evaluation` ; `train_q` appelle Q figée sans évaluation | Fait |
| NFR-04 tests avant entraînement | `docs/07` §7.3 | Exécution des tests avant tout run d'entraînement | Fait — Porte A franchie avant P3/P4 |
| NFR-05 entraînement / évaluation séparés | `docs/06` §6.4 ; `adr/ADR-005` | `train_q` puis `evaluate_policy` sur tables Q figées ; test de non-modification de Q (`tests/test_evaluation.py`) | Fait |
| NFR-06 évaluation gloutonne ε=0 avec départage aléatoire des ex æquo | `docs/05` §5.3–5.4 ; `docs/06` §6.3–6.4 ; `adr/ADR-003`, `adr/ADR-004` | Politique gloutonne, tirage uniforme des maximaux, flux dédié et reproductibilité (`tests/test_agent.py`, `tests/test_evaluation.py`) | Fait |
| NFR-07 config, graine, métriques enregistrées | `docs/06` §6.3, §6.6 | `results/logs/config_grille.json`, `run_metadata.json`, CSV d'épisodes et d'évaluation avec graines ; tests de reproductibilité | Fait |
| NFR-08 distinction terminaison/troncature | `docs/03` §3.7 ; `docs/04` §4.6 | `T8`, `T9` (`tests/test_environment.py`) ; colonnes et validation `termine`/`tronque` (`tests/test_evaluation.py`) | Fait |
| NFR-09 configurabilité | `docs/04` §4.3 ; `config/config_grille.json` | `tests/test_config.py`, récompenses lues depuis la config (`tests/test_transition.py`), limite d'épisode et reset configurables (`tests/test_environment.py`) | Fait |
| NFR-10 conclusions étayées | `README.md` ; `docs/06` §6.8 ; `rapport.md` | Chaque conclusion du rapport renvoie aux tableaux et runs mesurés ; pipeline rejoué à l'identique ; extension (`rapport.md` §7.4) et sensibilité au compteur initial (§7.5) séparées | Fait |
| OQ-05/09/17/18 tranchés | `docs/open-questions.md` ; `docs/10` `D-10`/`D-11`/`D-18`/`D-21` | Sensibilité BFS/performances (`tests/test_bfs.py`, `tests/test_experiments.py`) ; extension (`tests/test_experiments.py`, `results/tables/extension_variante*`) ; absence de condition d'échec testée (`tests/test_transition.py`) | Fait |
