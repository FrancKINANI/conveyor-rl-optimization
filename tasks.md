# Tâches

**Projet :** conveyor-rl-optimization
**Statut :** spécification alignée sur `subject.xlsx` (2026-12-22) ; implémentation, expériences, rapport et soutenance restant à faire
**Date :** 2026-12-22

**Légende**
- Priorité : **P0** bloquant, **P1** important, **P2** souhaitable.
- Statut : `À faire`, `En cours`, `Fait`, `Bloqué`.
- Les identifiants `FR-xx`, `NFR-xx`, `OQ-xx` renvoient aux documents `docs/`.

> Les tâches documentaires (P0, P1) sont terminées : la spécification, les contrats, la configuration et les diagrammes sont écrits et cohérents avec le classeur. La structure du dépôt (`src/conveyor_rl/`, `tests/`, `notebooks/`, `config/`, `experiments/`, `results/`) et la configuration `config/config_grille.json` existent. Les modules d'environnement, d'agent et de harnais restent à implémenter (P2–P4) : aucun résultat expérimental ne doit être considéré comme acquis avant l'exécution de P4.

---

## P0 — Vérification de l'énoncé (bloquant)

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P0-01 | Lire `subject.xlsx` et transcrire grille, murs, départs, `A`, `B`, dépôt (`OQ-01`) | — | P0 | Fait | Classeur lu (zip/XML) ; contraintes `H7` transcrites, coordonnées choisies et documentées dans `docs/04` et `open-questions.md` |
| P0-02 | Transcrire les récompenses : pas, bloqué, réussite, échec (`OQ-02`, `OQ-03`, `OQ-04`) | — | P0 | Fait | `H9` : convention additive `−1`, `−3`, `+20`, `−20` ; valeurs effectives et formule dans `docs/02` §2.3, `docs/03` §3.6, config avec `convention: additive` |
| P0-03 | Transcrire temporisation initiale, reset, ordre des événements, décrément sur blocage (`OQ-05` à `OQ-08`) | — | P0 | Fait | `C2`, `D2`, `E2`, `F2`, `H10` transcrits ; table de vérité `docs/04` §4.5 ; compteur initial `0` signalé comme choix de conception (`OQ-05`) |
| P0-04 | Transcrire décroissance epsilon, nombre d'épisodes d'éval, sélection du départ, limite 50 pas, contrainte 6–16, actions bloquées non masquées, déterminisme (`OQ-09` à `OQ-16`) | — | P0 | Fait | `H7`–`H16` transcrits ; interpolation linéaire et tirage uniforme des départs signalés comme choix de conception (`OQ-09`, `OQ-11`) ; départage aléatoire des ex æquo retenu en entraînement et en évaluation (`OQ-16` résolu) |
| P0-05 | Mettre à jour `docs/open-questions.md` : statut, source et preuve pour chaque `OQ` | P0-01..04 | P0 | Fait | `OQ-01` à `OQ-18` renseignées ; seuls des choix de conception restent à confirmer (non bloquants) |
| P0-06 | Réconcilier la spécification avec le classeur et lever les contradictions internes | P0-01..04 | P0 | Fait | Convention additive explicite, table 75×4, 4 actions sans masquage, protocole principale/robustesse/extension ; réserve documentée : `−20` non déclenché, tests unitaires à écrire |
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
| P1-07 | Documenter la justification de tous les choix (algorithmes, modélisation, protocole, architecture) | P1-01..06 | P1 | Fait | `docs/10-justification-des-choix.md` (`D-01` à `D-29`) et `adr/ADR-001` approfondi (options, critères, limites, conditions de réexamen) |

---

## P2 — Environnement

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P2-01 | Créer `config/config_grille.json` conforme à `docs/04` §4.3 | P1-02 | P0 | Fait | JSON valide, valeurs conformes au classeur et aux choix documentés |
| P2-02 | Implémenter la fonction de transition pure dans `src/conveyor_rl/transition.py` (blocage, transfert, décrément) | P1-01, P2-01 | P0 | À faire | Fonction sans effet de bord, récompenses lues depuis la configuration |
| P2-03 | Implémenter `src/conveyor_rl/environment.py` : espaces, `reset`, `step`, `info` | P2-02 | P0 | À faire | API conforme, `check_env` sans erreur |
| P2-04 | Implémenter le rendu textuel dans `src/conveyor_rl/visualization.py` | P2-03 | P2 | À faire | Grille lisible avec légende |
| P2-05 | Tests de transition dans `tests/test_transition.py` : entrée sur `A` à compteur 0/1/2, décrément, blocage | P2-02 | P0 | À faire | T1–T7 ; inclure décrément lors d'un pas bloqué avec `c > 0` et les quatre bords |
| P2-06 | Tests de fin d'épisode dans `tests/test_environment.py` : réussite, réussite au 50ᵉ pas, troncature, contrat Gymnasium | P2-03 | P0 | À faire | T8, T9 et `check_env` |
| P2-07 | Tests de configuration et BFS dans `tests/test_config.py` et `tests/test_bfs.py` : 5×5, 3 murs, 2 départs, solubilité en 6–16 pas | P2-01 | P0 | À faire | Bornes des coordonnées, unicité des murs, BFS 6/7 et 12/7 pas, états atteignables 27/22 |
| P2-08 | Valider la Porte A | P2-05..07 | P0 | À faire | Tous les tests environnement passent |

---

## P3 — Agent Q-learning

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P3-01 | Table Q `(75 × 4)` initialisée à zéro dans `src/conveyor_rl/agent.py` | P1-01 | P0 | À faire | Dimensions et initialisation vérifiées ; 9 lignes de murs jamais visitées |
| P3-02 | Politique epsilon-greedy avec départage aléatoire des égalités en entraînement et en évaluation | P3-01 | P0 | À faire | Test de sélection d'action ; les 4 actions restent tirables ; `π(s) = Uniform(argmax Q(s,a))` à l'évaluation |
| P3-03 | Deux calendriers : epsilon fixe 0,20 et décroissant 1,00 → 0,05 | P3-02 | P0 | À faire | Calendrier documenté et testé (`eps(0)`, `eps(1499)`) |
| P3-04 | Mise à jour Q avec distinction `terminated` / `truncated` | P3-01 | P0 | À faire | Cibles calculées à la main, test numérique terminal et tronqué |
| P3-05 | Boucle d'entraînement dans `src/conveyor_rl/training.py` : 1 500 épisodes, graines 11/22/33, flux aléatoires séparés | P3-02..04 | P0 | À faire | Runs reproductibles |
| P3-06 | Tests unitaires Q-learning dans `tests/test_agent.py` : mise à jour, glouton, égalités (entraînement et évaluation), exploration, reproductibilité | P3-04 | P0 | À faire | Tests passer ; flux d'évaluation `default_rng(20000 + graine)` distinct de l'environnement |
| P3-07 | Valider la Porte B | P3-06 | P0 | À faire | Mises à jour Q conformes |

---

## P4 — Expériences

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P4-01 | Lancer les runs d'entraînement : 2 configs × 3 graines × 1 500 épisodes | P3-07 | P0 | À faire | 6 tables Q sauvegardées |
| P4-02 | Évaluer 3 politiques × 2 scénarios, 100 épisodes/graine, graines 101–200, départs identiques, flux séparé | P4-01 | P0 | À faire | Mêmes départs pour toutes les politiques |
| P4-03 | Calculer les métriques : taux de réussite, récompense moyenne, pas moyens parmi réussites | P4-02 | P0 | À faire | Tableau par scénario |
| P4-04 | Produire la courbe d'apprentissage et le tableau comparatif | P4-01 | P0 | À faire | `results/figures/courbe_apprentissage.png` + `results/tables/` |
| P4-05 | Expliquer un échec pas à pas (trajectoire annotée) | P4-02 | P1 | À faire | Trajectoire commentée |
| P4-06 | Interpréter l'effet de la variante et vérifier la solubilité (`reset 2 → 1`) | P4-02 | P0 | À faire | BFS 12/7 pas ; mesurer si la politique figée exploite le détour ou boucle `A → B` |
| P4-07 | Produire et contrôler le journal de transitions CSV : colonnes, plages, complétude, clé unique, rejeu | P4-01 | P0 | À faire | `results/logs/journal_transitions.csv` ; tous les contrôles passent |
| P4-08 | Rejouer l'ensemble des runs et vérifier la reproductibilité | P4-01..07 | P0 | À faire | Résultats identiques sous mêmes graines |
| P4-09 | Valider la Porte C | P4-08 | P0 | À faire | Runs complets et journaux présents |

---

## P5 — Rapport et soutenance

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P5-01 | Rédiger le rapport court (10 sections) | P4-09 | P0 | À faire | Rapport relu |
| P5-02 | Préparer la démonstration : grille, épisode tracé, transfert, `A` refusé, mise à jour Q, trajectoire gloutonne, comparaison | P4-09 | P0 | À faire | Script de démo prêt |
| P5-03 | Préparer les réponses aux questions de soutenance | P5-01 | P1 | À faire | Fiche de réponses |
| P5-04 | Rejouer la démonstration de bout en bout | P5-02 | P0 | À faire | Démo sans erreur |
| P5-05 | Valider la Porte D | P5-01..04 | P0 | À faire | Conclusions étayées, limites énoncées |

---

## P6 — Relecture et rendu

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P6-01 | Vérifier dépendances, versions et commande d'exécution | P4-08 | P0 | À faire | Commande testée sur environnement propre |
| P6-02 | Vérifier README, liens et carte documentaire | P5-05 | P1 | À faire | Liens valides |
| P6-03 | Vérifier reproductibilité et propreté du dépôt | P4-08 | P0 | À faire | `git status` propre, résultats stables |
| P6-04 | Rendu final | Toutes | P0 | À faire | Dépôt poussé sur `origin/main` |

---

## P7 — Laboratoire RL interactif (extension future, après rendu)

> Conception de référence : `docs/09-laboratoire-rl.md`, `adr/ADR-006`, `adr/ADR-007`. Ces tâches ne bloquent pas le rendu actuel (P0–P6).

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P7-01 | Valider `docs/09` et les ADR-006/007 ; trancher `OQ-19` à `OQ-23` (dimensions, persistance, progression, déploiement, mode sujet/libre) | P6-04 | P1 | À faire | Décisions consignées dans `open-questions.md` et ADR mis à jour |
| P7-02 | Extraire ou encapsuler le moteur RL Python partagé (transition, environnement, Q-learning, évaluation, BFS) | P7-01 | P0 | À faire | Moteur importable ; non-régression sur T1–T9 et les calculs de référence |
| P7-03 | Backend FastAPI : schémas Pydantic, validation de configuration, routes `/api/v1/config/*` | P7-02 | P0 | À faire | Tests de contrat : bornes, chevauchements, solubilité, avertissements |
| P7-04 | Exécution asynchrone et persistance des runs : création, statuts, annulation, SQLite + artéfacts JSON/NPZ | P7-03 | P0 | À faire | Run relançable, historique durable, reprise après redémarrage |
| P7-05 | Endpoints résultats : métriques, courbes, politique gloutonne, trajectoire rejouable, export JSON/CSV | P7-04 | P0 | À faire | Contrats OpenAPI testés ; résultats conformes au moteur de référence |
| P7-06 | Frontend React : coquille applicative, éditeur de grille et paramètres avec rendu immédiat | P7-03 | P0 | À faire | Grille mise à jour en direct ; erreurs/avertissements serveur affichés en français |
| P7-07 | Frontend React : lanceur d'entraînement paramétrable et suivi de progression | P7-04, P7-06 | P0 | À faire | Lancement, progression, annulation et états des runs visibles |
| P7-08 | Frontend React : historique, filtres, courbes d'apprentissage et métriques comparatives | P7-05, P7-06 | P0 | À faire | Runs passés consultables et comparables sans ré-entraînement |
| P7-09 | Frontend React : visualisation de la politique et rejeu pas à pas des trajectoires | P7-05, P7-06 | P0 | À faire | Politique par compteur, compteur courant, événements et contrôles de lecture conformes au backend |
| P7-10 | Recette du laboratoire : tests E2E, documentation de lancement, revue sécurité/performance | P7-06..09 | P0 | À faire | Critères d'acceptation `docs/09` §9.8 satisfaits ; projet principal intact |

---

## Prochaines actions immédiates

1. **P2-01 / P2-02** : créer la configuration et la fonction de transition pure, puis les tests T1–T7.
2. **P2-03 / P2-06 / P2-07** : enveloppe Gymnasium, tests de fin d'épisode et BFS, pour franchir la Porte A.
3. **P3-01 à P3-06** : Q-learning et tests numériques, pour franchir la Porte B.
4. **P4-01 à P4-09** : runs, évaluations, journal et reproductibilité, pour franchir la Porte C.
5. Confirmer avec l'enseignant les choix de conception restants (`OQ-05`, `OQ-09`, `OQ-17`, `OQ-18`) avant de figer les runs.
