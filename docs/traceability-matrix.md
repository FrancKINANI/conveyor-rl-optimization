# Matrice de traçabilité des exigences

Chaque exigence de `docs/02-requirements.md` et `docs/cahier-des-charges.md` est reliée à une conception et à une vérification concrète. Les tests `T1`–`T9` et les contrôles de configuration/journal sont définis dans `docs/07-validation-plan.md` ; ils sont à écrire avec l'implémentation.

Les décisions et leurs alternatives sont justifiées dans `docs/10-justification-des-choix.md` et les ADR (`adr/`).

| Exigence | Conception / source | Vérification prévue | Statut |
|---|---|---|---|
| FR-01 grille 5×5 | `docs/04` §4.1 ; `config.grille.n` | Test de configuration + rendu de la carte | À écrire |
| FR-02 trois murs | `docs/04` §4.1–4.2 ; `config.grille.murs` | Test de configuration (`len(murs) == 3`) | À écrire |
| FR-03 deux départs, 6–16 pas | `docs/04` §4.1–4.2 ; `config.grille.departs` | BFS + assertion `6 <= d_init <= 16 and 6 <= d_var <= 16` | À écrire |
| FR-04 `A`, `B`, `D` | `docs/04` §4.1–4.2 ; `config.grille` | Test de distinction et de bornes des cases | À écrire |
| FR-05 quatre actions, aucune exclue | `docs/03` §3.4 ; `action_space = Discrete(4)` | Test de distribution des 4 actions ; `T7` | À écrire |
| FR-06 état encodé 75 valeurs, table 75×4 | `docs/03` §3.3 ; `docs/05` §5.1 ; `src/conveyor_rl/state.py` | Encodage/décodage : `tests/test_state.py` (fait) ; initialisation `Q` : à écrire | Partiel |
| FR-07 transfert `A → B` si compteur 0, reset 2 | `docs/03` §3.5 ; `docs/04` §4.5 ; `transition` | `T1` : `(B, 2)`, `transferred=True`, `r=−1` | À écrire |
| FR-08 décrément sans transfert, y compris bloqué | `docs/03` §3.5 ; `docs/04` §4.5 | `T4` + test de décrément sur blocage avec `c > 0` | À écrire |
| FR-09 entrée sur `A` avec compteur > 0 | `docs/04` §4.5 | `T2` et `T3` | À écrire |
| FR-10 API Gymnasium | `docs/04` §4.4–4.5 ; `ConveyorGridEnv` | `check_env` + `T6` | À écrire |
| FR-11 action bloquée `−4`, pas consommé | `docs/04` §4.5 | `T7`, `T8`, extension aux quatre bords | À écrire |
| FR-12 récompenses additives `−1, −3, +20, −20` | `docs/02` §2.3 ; `docs/03` §3.6 ; `config.recompenses` + `convention` | `T6` (`−len + 20`), `T7` (`−4`), `T9` (`+19`), rejeu du journal | À écrire |
| FR-13 terminaison / troncature, réussite au 50ᵉ pas | `docs/04` §4.6 | `T8`, `T9`, assertion d'exclusivité dans le journal | À écrire |
| FR-14 Q-learning shape, hyperparamètres, graines | `docs/05` §5.1–5.2 ; `config.q_learning` | Test d'initialisation et de mise à jour ; 6 runs `(mode, graine)` | À écrire |
| FR-15 ε fixe / décroissant, départage aléatoire (entraînement et évaluation) | `docs/05` §5.3–5.4 ; `adr/ADR-003` | Test de la formule ε, de la distribution du départage et du flux dédié `20000 + graine` | À écrire |
| FR-16 Q update terminaison vs troncature | `docs/03` §3.7 ; `docs/05` §5.6 | Tests numériques terminal et tronqué | À écrire |
| FR-17 évaluation 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines 101–200, mêmes départs | `docs/06` §6.4 ; `config.evaluation.graines` | Test d'égalité des départs + vérification du nombre d'épisodes | À écrire |
| FR-18 variante reset 2→1, réévaluation figée, solution possible | `docs/03` §3.5 ; `docs/04` §4.2 ; `docs/06` §6.2 | `T5` ; BFS variante 12/7 ; test de réévaluation sans ré-entraînement | À écrire |
| FR-19 métriques et tableau par scénario | `docs/06` §6.5 ; `summarize` | Test des agrégats sur un jeu de résultats synthétique | À écrire |
| FR-20 journal CSV et contrôles | `docs/06` §6.6 | Tests de colonnes, plages, unicité, continuité, rejeu, indicateur final | À écrire |
| FR-21 livrables et commandes | `docs/08` ; `README.md` | Revue des livrables et documentation d'exécution | À faire |
| FR-22 démonstration trajectoire + Q update | `docs/08` §8.3 | Script de démonstration et mise à jour Q calculée à la main | À écrire |
| NFR-01 déterminisme | `docs/03` §3.2 ; `transition` pure | `T1`–`T9` ; absence de tirage dans `transition` | À écrire |
| NFR-02 reproductibilité | `docs/06` §6.3 | Test de répétition à graines égales | À écrire |
| NFR-03 séparation environnement / agent | `docs/05` §5.7 ; `adr/ADR-005` | Revue de `src/conveyor_rl/transition.py`, `environment.py` et `training.py` | À faire |
| NFR-04 tests avant entraînement | `docs/07` §7.3 | Exécution des tests avant tout run d'entraînement | À faire |
| NFR-05 entraînement / évaluation séparés | `docs/06` §6.4 ; `adr/ADR-005` | Revue du harnais : `train_q` puis évaluation avec Q figée | À faire |
| NFR-06 évaluation gloutonne ε=0 avec départage aléatoire des ex æquo | `docs/05` §5.3–5.4 ; `docs/06` §6.3–6.4 ; `adr/ADR-003`, `adr/ADR-004` | Test de politique gloutonne, de tirage uniforme parmi les maximaux et de reproductibilité du flux dédié | À écrire |
| NFR-07 config, graine, métriques enregistrées | `docs/06` §6.3, §6.6 | Test de présence de la configuration et des graines dans les artefacts | À écrire |
| NFR-08 distinction terminaison/troncature | `docs/03` §3.7 ; `docs/04` §4.6 | `T8`, `T9` ; colonnes `termine`/`tronque` | À écrire |
| NFR-09 configurabilité | `docs/04` §4.3 ; `config/config_grille.json` | Test de lecture des paramètres depuis la configuration | À écrire |
| NFR-10 conclusions étayées | `README.md` ; `docs/06` §6.8 | Revue du rapport : chaque conclusion reliée à un run | À faire |
