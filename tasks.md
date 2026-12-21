# Tâches

**Projet :** conveyor-rl-optimization
**Statut :** liste de travail initiale
**Date :** 2026-12-21

**Légende**
- Priorité : **P0** bloquant, **P1** important, **P2** souhaitable.
- Statut : `À faire`, `En cours`, `Fait (v1) — à valider`, `Fait`, `Bloqué`.
- Les identifiants `FR-xx`, `NFR-xx`, `OQ-xx` renvoient aux documents `docs/`.

> Le prototype `conveyor-rl-optimization_v1/` couvre une partie des phases P2 à P4. Ces éléments sont marqués `Fait (v1) — à valider` : ils ne deviennent `Fait` qu'après audit contre la spécification gelée et passage des tests.

---

## P0 — Vérification de l'énoncé (bloquant)

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P0-01 | Rouvrir `subject.xlsx` et transcrire grille, murs, départs, `A`, `B`, dépôt (`OQ-01`) | — | P0 | À faire | Valeurs reportées dans la config et la spec |
| P0-02 | Transcrire les récompenses : pas, bloqué, réussite, échec (`OQ-02`, `OQ-03`, `OQ-04`) | — | P0 | À faire | Table de récompenses exacte dans la spec |
| P0-03 | Transcrire temporisation initiale, reset, ordre des événements, décrément sur blocage (`OQ-05` à `OQ-08`) | — | P0 | À faire | Règle de transition sans ambiguïté |
| P0-04 | Transcrire décroissance epsilon, nombre d'épisodes d'éval, sélection du départ, limite 50 pas, contrainte 6–16, actions invalides, déterminisme (`OQ-09` à `OQ-15`) | — | P0 | À faire | Valeurs et règles dans le protocole |
| P0-05 | Mettre à jour `docs/open-questions.md` : statut et décision pour chaque `OQ` | P0-01..04 | P0 | À faire | Aucun `OQ` bloquant ouvert |
| P0-06 | Auditer le prototype v1 contre la spec transcrite et lister les écarts | P0-01..04 | P0 | À faire | Liste d'écarts dans `tasks.md` ou une note |
| P0-07 | Geler la spécification (supprimer les « à déterminer ») | P0-05, P0-06 | P0 | À faire | Docs 02–04 sans TBD |

---

## P1 — Spécification et configuration

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P1-01 | Finaliser le MDP : états, actions, transition, récompense, `gamma`, fins d'épisode | P0-07 | P0 | Fait (v1) — à valider | `docs/03-problem-formalization.md` cohérent |
| P1-02 | Finaliser `config_grille.json` : grille, cases, récompenses, limites, hyperparamètres | P0-07 | P0 | À faire | JSON valide et relu |
| P1-03 | Valider les contrats `reset`/`step` et les cas limites | P0-07 | P0 | Fait (v1) — à valider | `docs/04-environment-specification.md` |
| P1-04 | Mettre à jour les ADR si une décision change | P0-07 | P1 | À faire | `adr/ADR-001` à `005` à jour |
| P1-05 | Mettre à jour la matrice de traçabilité | P1-01..04 | P1 | À faire | `docs/traceability-matrix.md` complet |
| P1-06 | Produire les diagrammes Archify (architecture, règle de transition, pipeline, cycle de vie) | P1-01, P1-03 | P1 | Fait | `docs/diagrammes/` ; sources épinglées et contrôles Archify passés |

---

## P2 — Environnement

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P2-01 | Implémenter la fonction de transition pure (blocage, transfert, décrément) | P1-01 | P0 | Fait (v1) — à valider | Fonction sans effet de bord |
| P2-02 | Implémenter la classe Gymnasium : espaces, `reset`, `step`, `info` | P2-01 | P0 | Fait (v1) — à valider | API conforme |
| P2-03 | Implémenter le rendu textuel | P2-02 | P2 | Fait (v1) — à valider | Grille lisible avec légende |
| P2-04 | Tests de transition : entrée A à compteur 0/1/2, décrément, blocage | P2-01 | P0 | À faire | Tests déterministes passer |
| P2-05 | Tests de fin d'épisode : réussite, réussite au 50ᵉ pas, troncature, contrat Gymnasium | P2-02 | P0 | À faire | `terminated`/`truncated` corrects |
| P2-06 | Tests de configuration : 5×5, 3 murs, 2 départs, solubilité en 6–16 pas | P1-02 | P0 | À faire | Contrôles de config passer |
| P2-07 | Valider la Porte A | P2-04..06 | P0 | À faire | Tous les tests environnement passent |

---

## P3 — Agent Q-learning

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P3-01 | Table Q `(états × 4)` initialisée à zéro | P1-01 | P0 | Fait (v1) — à valider | Dimensions et init vérifiées |
| P3-02 | Politique epsilon-greedy avec départage aléatoire des égalités | P3-01 | P0 | Fait (v1) — à valider | Test de sélection d'action |
| P3-03 | Deux calendriers : epsilon fixe 0,20 et décroissant 1,00 → 0,05 | P3-02 | P0 | Fait (v1) — à valider | Calendrier documenté et testé |
| P3-04 | Mise à jour Q avec distinction `terminated` / `truncated` | P3-01 | P0 | Fait (v1) — à valider | Test T-09 : cibles calculées à la main |
| P3-05 | Boucle d'entraînement : 1 500 épisodes, graines 11/22/33, flux aléatoires séparés | P3-02..04 | P0 | Fait (v1) — à valider | Runs reproductibles |
| P3-06 | Tests unitaires Q-learning : mise à jour, glouton, égalités, exploration | P3-04 | P0 | À faire | Tests passer |
| P3-07 | Valider la Porte B | P3-06 | P0 | À faire | Mises à jour Q conformes |

---

## P4 — Expériences

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P4-01 | Lancer les runs d'entraînement : 2 configs × 3 graines × 1 500 épisodes | P3-07 | P0 | Fait (v1) — à valider | 6 tables Q sauvegardées |
| P4-02 | Évaluer 3 politiques × 2 scénarios, 100 épisodes/graine, graines 101–200, départs identiques, flux séparé | P4-01 | P0 | Fait (v1) — à valider | Mêmes départs pour toutes les politiques |
| P4-03 | Calculer les métriques : taux de réussite, récompense moyenne, pas moyens parmi réussites | P4-02 | P0 | Fait (v1) — à valider | Tableau par scénario |
| P4-04 | Produire la courbe d'apprentissage et le tableau comparatif | P4-01 | P0 | Fait (v1) — à valider | `resultats/courbe_apprentissage.png` + tableau |
| P4-05 | Expliquer un échec pas à pas (trajectoire annotée) | P4-02 | P1 | Fait (v1) — à revoir | Trajectoire commentée |
| P4-06 | Interpréter l'effet de la variante et vérifier la solubilité (`reset 2 → 1`) | P4-02 | P0 | Fait (v1) — à revoir | Analyse par départ (0 % vs 100 %) |
| P4-07 | Produire et contrôler le journal de transitions CSV : colonnes, plages, complétude, clé unique, rejeu | P4-01 | P0 | Fait (v1) — à contrôler | `resultats/journal_transitions.csv` ; tous les contrôles passent |
| P4-08 | Réexécuter tout le notebook et comparer aux résultats de référence | P4-01..07 | P0 | À faire | Résultats identiques sous mêmes graines |
| P4-09 | Valider la Porte C | P4-08 | P0 | À faire | Runs complets et logs présents |

---

## P5 — Rapport et soutenance

| ID | Tâche | Dépend de | Priorité | Statut | Preuve / critère |
|---|---|---|---|---|---|
| P5-01 | Rédiger le rapport court (10 sections) | P4-09 | P0 | À faire | Rapport relu |
| P5-02 | Préparer la démonstration : grille, épisode tracé, transfert, A refusé, mise à jour Q, trajectoire gloutonne, comparaison | P4-09 | P0 | À faire | Script de démo prêt |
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

## Prochaines actions immédiates

1. **P0-01 à P0-04** : rouvrir `docs/sujet/subject.xlsx` et transcrire toutes les valeurs.
2. **P0-05 et P0-06** : mettre à jour `open-questions.md` et auditer le prototype v1.
3. **P0-07** : geler la spécification avant toute nouvelle implémentation.
