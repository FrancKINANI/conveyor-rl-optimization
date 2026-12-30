# Plan de projet

**Projet :** conveyor-rl-optimization
**Objet :** ordonnancer la vérification de l'énoncé, la conception, l'implémentation, l'expérimentation et la restitution.
**Statut :** spécification alignée sur le classeur `subject.xlsx` ; environnement, agent, expériences reproductibles, rapport, notebook et démonstration livrés (portes A à D franches) ; relecture finale, cahier des charges et rendu P6 clôturés le 30 décembre 2026 ; laboratoire P7 livré (P7.1–P7.5).
**Date :** 2026-12-30

---

## 1. Principe directeur

1. **Vérifier avant de figer** : le classeur `docs/sujet/subject.xlsx` est la source de vérité. Toute valeur non lue dans le classeur reste une hypothèse (`OQ-xx`).
2. **Tester l'environnement avant d'entraîner** : une courbe d'apprentissage ne prouve pas qu'une transition est correcte.
3. **Figer le protocole avant de comparer** : mêmes départs, mêmes graines, mêmes conditions pour tous les agents.
4. **Ne conclure que sur des résultats réexécutés** : aucun chiffre recopié sans exécution.

---

## 2. Phases

| Phase | Objectif | Entrées | Sorties | Critère de sortie |
|---|---|---|---|---|
| **P0 — Vérification de l'énoncé** | Résoudre les questions ouvertes `OQ-01` à `OQ-18` | `subject.xlsx`, `open-questions.md` | Registre mis à jour, valeurs transcrites et sourcées | Tous les `OQ` bloquants résolus ; choix de conception signalés |
| **P1 — Gel de la spécification** | MDP, grille, récompenses, contrats et ADR cohérents | Sorties P0 | `02-requirements`, `03-problem-formalization`, `04-environment-specification`, `config/config_grille.json` | Aucun « à déterminer » dans la spec |
| **P2 — Environnement** | Implémenter et tester la dynamique | Spec gelée | Module environnement + tests | Porte A franchie |
| **P3 — Agent Q-learning** | Implémenter et tester l'apprentissage | Environnement validé | Module agent + tests | Porte B franchie |
| **P4 — Expériences** | Entraîner, évaluer, journaliser, interpréter | Agent validé, protocole figé | Courbe, tableaux, CSV, analyse d'échec, effet variante | Porte C franchie |
| **P5 — Rapport et soutenance** | Restituer et démontrer | Résultats validés | Rapport, démonstration, réponses aux questions | Porte D franchie |
| **P6 — Relecture et rendu** | Vérifier la conformité finale | Tous les livrables | Dépôt propre et vérifié | Checklist de rendu complète |
| **P7 — Laboratoire RL interactif (extension future, après rendu)** | Développer le laboratoire React/FastAPI décrit dans `docs/09-laboratoire-rl.md` dans l'ordre P7.1 moteur partagé → P7.2 contrats API/backend → P7.3 jobs/persistance → P7.4 frontend React → P7.5 recette | Projet P6 rendu, `docs/09`, `ADR-006`, `ADR-007`, `OQ-19` à `OQ-23` tranchées | Moteur Python importable et partagé, API FastAPI/OpenAPI, persistance SQLite + artéfacts, frontend React sans règles métier, recette Docker locale | Critères d'acceptation `docs/09` §9.8 satisfaits ; invariant frontend vérifié |

---

## 3. Jalons

| Jalon | Fin de phase | Preuve attendue |
|---|---|---|
| **M0 — Énoncé clarifié** | P0 | `open-questions.md` sans question bloquante ouverte |
| **M1 — Spec gelée** | P1 | Docs 02–04 + config + ADR à jour |
| **M2 — Environnement approuvé** | P2 | Tests de configuration et de transition passés (Porte A) |
| **M3 — Agent approuvé** | P3 | Mises à jour Q vérifiées à la main (Porte B) |
| **M4 — Expériences approuvées** | P4 | Runs complets, logs, courbe, métriques (Porte C) — **fait** |
| **M5 — Rapport approuvé** | P5 | Rapport + démonstration rejouée (Porte D) — **fait** |
| **M6 — Rendu** | P6 | Dépôt vérifié, cahier des charges finalisé et poussé — **fait le 30 décembre 2026** (portes A–D franchies ; champs non communiqués explicités) |
| **M7 — Laboratoire (optionnel, après M6)** | P7 | Les quatre blocs du laboratoire fonctionnels et testés (`docs/09` §9.8) |

---

## 4. Planning indicatif

| Semaine | Phase | Livrable principal |
|---|---|---|
| S1 | P0 — Vérification de l'énoncé | Registre `OQ` résolu, valeurs transcrites |
| S2 | P1 — Gel de la spécification | Spec et configuration figées |
| S3 | P2 — Environnement | Module + tests, Porte A |
| S4 | P3 — Agent | Module Q-learning + tests, Porte B |
| S5 | P4 — Expériences | Résultats, CSV, courbe, analyse, Porte C |
| S6 | P5 + P6 — Rapport et rendu | Rapport, démo, dépôt final |

Les durées sont indicatives. La priorité est de ne pas passer à la phase suivante sans avoir franchi la porte précédente.

---

## 5. Dépendances critiques

```text
OQ résolues (P0)
   └──> Spec gelée (P1)
           ├──> Environnement testé (P2, Porte A)
           │       └──> Agent testé (P3, Porte B)
           │               └──> Expériences reproductibles (P4, Porte C)
           │                       └──> Rapport + démo (P5, Porte D)
```

Trois chaînes bloquent tout le reste :
- **Énoncé mal transcrit** → tout le projet est faux.
- **Transition incorrecte** → l'agent apprend une mauvaise dynamique.
- **Protocole d'évaluation non figé** → comparaison biaisée entre agents.

---

## 6. Livrables et emplacements

| Livrable | Chemin | Phase |
|---|---|---|
| Code source du moteur RL | `src/conveyor_rl/` | P2–P4 |
| Notebook exécutable | `notebooks/projet_convoyeur_rl.ipynb` | P2–P4 |
| Configuration de la grille | `config/config_grille.json` | P1–P2 |
| Journal de transitions | `results/logs/journal_transitions.csv` | P4 |
| Courbe d'apprentissage | `results/figures/courbe_apprentissage.png` | P4 |
| Tableaux comparatifs | `results/tables/` | P4 |
| Tests | `tests/` | P2–P4 |
| Rapport court | `rapport.md` + fiche de soutenance `docs/08-report-and-defense.md` | P5 |
| Démonstration rejouable | `scripts/demo.py` | P5 |
| Documentation de conception | `docs/`, `adr/` | P0–P1 |
| Analyses complémentaires (extension, sensibilité) | `experiments/runs/extension_variante/`, `results/tables/extension_variante*`, `results/tables/sensibilite_compteur_initial*` | P4 |
| Registre des décisions et justification des choix | `docs/10-justification-des-choix.md` | P0–P1 |
| Conception du laboratoire RL | `docs/09-laboratoire-rl.md`, `adr/ADR-006`, `adr/ADR-007` | P7 (cadré et accepté, `OQ-19` à `OQ-23` tranchées ; P7.1–P7.5 implémentés) |
| Laboratoire RL (backend + frontend) | moteur partagé `src/conveyor_rl/` ; backend `lab/backend/app/` (couches repository SQLite + artéfacts, exécution, jobs, résultats, service, adaptateur FastAPI mince) ; frontend React `lab/frontend/` (Vite + TypeScript, client API unique, quatre vues, tests Vitest) ; stack Docker Compose locale `lab/docker-compose.yml` + `lab/scripts/smoke_test.py` | P7 livré (P7.1–P7.5 faits) |
| Plan et suivi | `plan.md`, `tasks.md` | Transverse |

---

## 7. Risques et parades

| ID | Risque | Parade |
|---|---|---|
| R-1 | Valeurs de l'énoncé mal transcrites | P0 : relire le classeur, tracer chaque valeur (source + preuve) dans `open-questions.md` |
| R-2 | Confusion terminaison / troncature | Tests T8/T9, distinction documentée (`docs/03` §3.7, `docs/04` §4.6), rejeu du journal |
| R-3 | Départs différents entre politiques | `reset(seed)` identique, contrôle systématique |
| R-4 | Surinterprétation de 3 graines | Limites explicites dans le rapport, pas de test inférentiel |
| R-5 | Documentation désynchronisée du code | Matrice de traçabilité mise à jour à chaque changement |
| R-6 | Implémentation non conforme à la spécification | Tests de la Porte A et matrice de traçabilité revue à chaque changement |
| R-7 | Divergence entre le moteur RL du laboratoire et celui du projet principal, ou règles dupliquées dans le frontend | Moteur Python partagé obligatoire (import unique, aucune copie) ; non-régression sur T1–T9 et les 192 tests ; revue et test d'architecture interdisant toute règle de transition, récompense, BFS, évaluation ou Q-learning côté client |
| R-8 | Configurations invalides ou coûteuses dans le laboratoire | Validation serveur systématique, bornes sur grille/épisodes/runs, aucune exécution de code utilisateur |

---

## 8. Definition of Done

Le projet est terminé lorsque :

- [x] Tous les `OQ` sont résolus ou explicitement documentés comme choix de conception (`OQ-05/09/17/18` tranchés ; `OQ-19` à `OQ-23` tranchées pour P7 ; extension et sensibilité exécutées).
- [x] La spécification ne contient plus de « à déterminer ».
- [x] Les portes A, B, C et D sont franchies.
- [x] Le notebook s'exécute de bout en bout avec la commande documentée.
- [x] Le CSV passe les contrôles de plage, complétude, unicité et rejeu.
- [x] Les résultats présentés proviennent d'une réexécution complète.
- [x] Le rapport et la démonstration sont prêts.
- [x] Clôture P6 : vérification finale de propreté et de cohérence, cahier des charges finalisé (champs administratifs non communiqués explicités) et dépôt poussé sur `origin/main` le 30 décembre 2026.

> **Laboratoire RL.** La phase P7 (`docs/09-laboratoire-rl.md`) est une extension post-rendu : elle ne fait pas partie de la Definition of Done du rendu P6 et ne retarde pas P4–P6. P7.1 (moteur partagé et validation), P7.2 (backend FastAPI, schémas Pydantic, routes de configuration), P7.3 (couches repository/exécution/jobs/résultats/service, persistance SQLite + artéfacts, endpoints métriques/politique/trajectoire/export), P7.4 (frontend React, quatre vues consommant uniquement l'API, tests Vitest, garde-fou d'architecture) et P7.5 (stack Docker Compose locale `127.0.0.1`, volume persistant `lab-data`, test de fumée E2E) sont livrés.
