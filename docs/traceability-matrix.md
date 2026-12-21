# Matrice de traçabilité des exigences

Chaque exigence de `docs/02-requirements.md` et `docs/cahier-des-charges.md` est reliée à une conception et à une vérification concrète. Les preuves v1 renvoient au notebook `conveyor-rl-optimization_v1/projet_convoyeur_rl.ipynb` (cellules indiquées) ; les tests à écrire sont référencés dans `tasks.md`.

| Exigence | Conception / source | Vérification concrète | Statut |
|---|---|---|---|
| FR-01 grille 5×5 | `docs/04` §4.1 ; `config.grille.n` | Assertion de config (cellule 2) + carte affichée (cellule 4) | Existant v1 — à rejouer |
| FR-02 trois murs | `docs/04` §4.1 ; `config.grille.murs` | `assert len(WALLS) == 3` (cellule 2) | Existant v1 — à rejouer |
| FR-03 deux départs, 6–16 pas | `docs/04` §4.1–4.2 ; `config.grille.departs` | BFS + `assert 6 <= d_init <= 16 and 6 <= d_var <= 16` (cellule 4 ; 6/7 et 12/7 pas) ; méthode §4.2 | Existant v1 — à rejouer |
| FR-04 `A`, `B`, `D` | `docs/04` §4.1–4.2 ; `config.grille` | Assertion cases distinctes hors murs (cellule 2) ; compléter contrôle de bornes | Existant v1 — test bornes à ajouter |
| FR-05 quatre actions, aucune exclue | `docs/03` §3.4 ; `action_space = Discrete(4)` | `rng.integers(4)` et `flatnonzero` sur 4 colonnes (cellule 10) ; T7 (cellule 8) | Existant v1 |
| FR-06 état encodé 75 valeurs, table 75×4 | `docs/03` §3.3 ; `docs/05` §5.1 | `encode`/`decode` (cellule 4) ; `Q = np.zeros((N_STATES, 4))` (cellule 10) ; table de vérité §4.5 | Existant v1 — test unitaire encodage à ajouter |
| FR-07 transfert `A → B` si compteur 0, reset 2 | `docs/03` §3.5 ; `docs/04` §4.5 ; `transition` (cellule 4) | T1 (cellule 8) : `(B, 2)`, `transferred=True`, `r=−1` | Existant v1 |
| FR-08 décrément sans transfert, y compris bloqué | `docs/03` §3.5 ; `docs/04` §4.5 | T4 (cellule 8) ; table §4.5 | Partiel — test décrément sur blocage à ajouter (`P2-04`) |
| FR-09 entrée sur `A` avec compteur > 0 | `docs/04` §4.5 | T2 et T3 (cellule 8) | Existant v1 |
| FR-10 API Gymnasium | `docs/04` §4.4–4.5 ; `ConveyorGridEnv` (cellule 6) | `check_env(ConveyorGridEnv())` (cellule 6) ; T6 (cellule 8) | Existant v1 |
| FR-11 action bloquée `−4`, pas consommé | `docs/04` §4.5 | T7 et T8 (cellule 8) ; bords à compléter | Existant v1 — bords à compléter |
| FR-12 récompenses additives `−1, −3, +20, −20` | `docs/02` §2.3 ; `docs/03` §3.6 ; `config.recompenses` + `convention` | T6 (`−len + 20`), T7 (`−4`), T9 (`+19`) (cellule 8) ; rejeu journal (cellule 19) | Existant v1 — `−20` non déclenché (`OQ-17`) |
| FR-13 terminaison / troncature, réussite au 50ᵉ pas | `docs/04` §4.6 | T8 et T9 (cellule 8) ; assertion indicateurs exclusifs (cellule 19) | Existant v1 |
| FR-14 Q-learning shape, hyperparamètres, graines | `docs/05` §5.1–5.2 ; `config.q_learning` | `train_q` (cellule 10) ; 6 runs `(mode, graine)` | Existant v1 — test unitaire init/Q à ajouter (`P3-06`) |
| FR-15 ε fixe / décroissant, départage aléatoire | `docs/05` §5.3–5.4 | Formule ε et `rng.choice(np.flatnonzero(q == q.max()))` (cellule 10) | Existant v1 — test distribution à ajouter |
| FR-16 Q update terminaison vs troncature | `docs/03` §3.7 ; `docs/05` §5.6 | `target = r if term else r + GAMMA * Q[s2].max()` (cellule 10) ; exemple §8.1 (cellule 21) | Existant v1 — test numérique troncature à ajouter (`P3-06`) |
| FR-17 évaluation 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines 101–200, mêmes départs | `docs/06` §6.4 ; `config.evaluation.graines` | Boucle `run_policy` sur `EVAL_SEEDS` (cellule 14) ; assertion `starts_by_policy` (cellule 14) | Existant v1 — à rejouer |
| FR-18 variante reset 2→1, réévaluation figée, solution possible | `docs/03` §3.3 ; `docs/06` §6.2 | T5 (cellule 8) ; BFS variante 12/7 (cellule 4) ; `SCENARIOS` et tables figées (cellule 14) | Existant v1 — à rejouer |
| FR-19 métriques et tableau par scénario | `docs/06` §6.5 ; `summarize` (cellule 14) | `SUMMARY` par scénario/politique (cellule 14) ; bilan §9 | Existant v1 — chiffres historiques |
| FR-20 journal CSV et contrôles | `docs/06` §6.6 ; cellule 19 | Assertions colonnes, plages, unicité, continuité, rejeu, indicateur final (cellule 19) | Existant v1 — à rejouer |
| FR-21 livrables et commandes | `docs/08` ; `README.md` ; `conveyor-rl-optimization_v1/README.md` | Notebook, config JSON, CSV, courbe présents ; documentation d'exécution | Partiel — rapport final à rédiger |
| FR-22 démonstration trajectoire + Q update | `docs/08` §8.3 | §8.1 et §8.2 (cellules 21, 24) ; §8.3 extension (cellule 26) | Existant v1 — script de démo à préparer |
| NFR-01 déterminisme | `docs/03` §3.2 ; `transition` pure | T1–T9 (cellule 8) ; absence de tirage dans `transition` | Existant v1 |
| NFR-02 reproductibilité | `docs/06` §6.3 | Flux séparés (cellules 10, 14) | Test de répétition à ajouter (`P3-06`) |
| NFR-03 séparation environnement / agent | `docs/05` §5.7 ; `adr/ADR-005` | Fonctions distinctes `transition`/`ConveyorGridEnv` vs `train_q` | Existant v1 |
| NFR-04 tests avant entraînement | `docs/07` §7.3 | T1–T9 exécutés avant la cellule 10 dans le notebook | Existant v1 — tests unitaires autonomes à ajouter |
| NFR-05 entraînement / évaluation séparés | `docs/06` §6.4 ; `adr/ADR-005` | `train_q` (cellule 10) puis `run_policy` avec `greedy_policy` (cellule 14), Q figée | Existant v1 |
| NFR-06 évaluation gloutonne ε=0 | `docs/05` §5.3 ; `docs/06` §6.4 | `greedy_policy` = `argmax(Q[s])` (cellule 14) ; `OQ-16` sur départage en éval | Existant v1 — décision départage à trancher |
| NFR-07 config, graine, métriques enregistrées | `docs/06` §6.3, §6.6 | `config_grille.json` écrit (cellule 2) ; CSV avec `run`/`episode` (cellule 19) ; colonne `seed_entrainement` (cellule 14) | Existant v1 |
| NFR-08 distinction terminaison/troncature | `docs/03` §3.7 ; `docs/04` §4.6 | T8, T9 (cellule 8) ; colonnes `termine`/`tronque` (cellule 19) | Existant v1 |
| NFR-09 configurabilité | `docs/04` §4.3 ; `config_grille.json` | Lecture des paramètres depuis `CONFIG` (cellule 2) | Existant v1 |
| NFR-10 conclusions étayées, résultats historiques étiquetés | `README.md` ; `docs/06` §6.8 | Tableaux étiquetés « historiques » ; réexécution P4-08 à faire | Partiel — réexécution à faire |
