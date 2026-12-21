# Conveyor RL Optimization

**Apprentissage par renforcement pour le routage sur un convoyeur à transfert différé**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Gymnasium](https://img.shields.io/badge/Environnement-Gymnasium-green)
![Q-learning](https://img.shields.io/badge/Algorithme-Q--learning-orange)
![Statut](https://img.shields.io/badge/Statut-prototype%20v1-yellow)

Un robot évolue dans un **gridworld 5×5**. Pour atteindre le dépôt, il doit exploiter une règle de **transfert différé** entre deux cases `A` et `B`, gouvernée par un compteur de temporisation. Le projet compare un agent **Q-learning tabulaire** — exploration fixe ou décroissante — à une **baseline aléatoire**, sur la grille initiale et sur une variante du paramètre de temporisation.

---

## Le problème

```text
        c0   c1   c2   c3   c4
r0       .    .    .    .   S1
r1       .    .    .    .    .
r2       .    .    #    .    .
r3       D    #   S0    #    .
r4       A    .    B    .    .
```

`#` mur · `A` entrée du convoyeur · `B` sortie du convoyeur · `D` dépôt · `S0`, `S1` départs.

**Règle de transfert différé.**

1. Entrer sur `A` avec un compteur à `0` **téléporte** immédiatement l'agent en `B` et remet le compteur à `2`.
2. Chaque pas **sans transfert** décrémente le compteur d'un cran (plancher `0`).
3. Entrer sur `A` avec un compteur **strictement positif** ne transfère pas : l'agent peut alors traverser `A`.
4. Atteindre `D` termine l'épisode avec succès. Atteindre **50 pas** sans réussite produit une **troncature**.

**Actions bloquées.** Les quatre actions restent toujours disponibles, y compris lorsqu'elles visent un mur ou le bord de la grille : aucune action n'est masquée. Une action bloquée laisse la position inchangée, décrémente le compteur (plancher `0`), consomme un pas et reçoit la pénalité de blocage.

**Convention de récompense (additive).** L'énoncé attribue `−1` par action, `−3` supplémentaires pour un déplacement bloqué, `+20` supplémentaires en cas de réussite et `−20` supplémentaires en cas d'échec défini par le sujet. La configuration stocke ces **composantes** (`recompenses.pas`, `bloque`, `reussite`, `echec`) et le code les additionne. Valeurs effectives : `−1` pour un pas normal, `−4` pour un pas bloqué (`−1 − 3`), `+19` pour un pas de réussite (`−1 + 20`). Aucune condition d'échec n'étant définie par le sujet, la composante `−20` n'est jamais appliquée.

Le départ `S0` est enfermé dans une poche dont la seule sortie est `B`. La solution consiste à **entrer deux fois sur `A`** : une première fois pour déclencher le transfert et armer le compteur, une seconde fois pendant que le compteur est encore positif pour franchir `A` et rejoindre le dépôt.

**Variante.** Après transfert, le compteur est remis à `1` au lieu de `2`. La manœuvre en deux entrées sur `A` apprise en référence ne fonctionne plus : depuis `S0`, le compteur retombe à `0` avant la seconde entrée sur `A`, ce qui déclenche un nouveau transfert en boucle. `S0` reste cependant **soluble** par un détour de 12 pas qui contourne `A` (vérifié par BFS) ; `S1` reste soluble en 7 pas. Une politique figée entraînée sur la référence n'exploite pas ce détour : en évaluation historique, elle réussit depuis `S1` mais échoue depuis `S0`, d'où un taux global d'environ 50 % avec un tirage uniforme des départs.

---

## Chiffres clés

| Élément | Valeur |
|---|---|
| Environnement | Grille 5×5, 3 murs, 2 départs, cases `A`, `B`, `D` — carte v1 conforme aux contraintes de l'énoncé (trajets optimaux de 6 et 7 pas en référence, 12 et 7 en variante) |
| État | `(position, compteur)` encodé en entier — `etat = position × 3 + compteur` (0..74) ; table Q directe **75 × 4**, dont 9 lignes de murs jamais atteintes (66 combinaisons sur cases traversables, dont 27 atteignables depuis les départs en référence et 22 en variante) |
| Actions | 4 : nord, sud, est, ouest — toutes sélectionnables, aucune exclusion des actions bloquées |
| Récompenses (composantes additives) | `−1` par action, `−3` si bloqué, `+20` si réussite, `−20` si échec du sujet. Effectif : `−1` normal, `−4` bloqué, `+19` réussite ; `−20` non déclenché |
| Fin d'épisode | Réussite → `terminated` ; 50 pas → `truncated` |
| Algorithme | Q-learning tabulaire, `α = 0,10`, `γ = 0,95` |
| Exploration | ε fixe `0,20` **et** ε décroissant `1,00 → 0,05` |
| Entraînement | 1 500 épisodes × 3 graines (`11`, `22`, `33`) × 2 configurations d'exploration (sur la grille initiale uniquement) |
| Évaluation | 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines `101–200` |
| Variante | Compteur remis à `1` après transfert (au lieu de `2`) |

---

## Résultats historiques du prototype v1 (non revalidés)

> **Statut : résultats historiques.** Ces chiffres proviennent de l'exécution d'origine du prototype v1 et n'ont pas été réexécutés ni audités depuis la réorganisation. **Aucun résultat n'est considéré comme validé à ce stade.** Ils seront remplacés par les résultats de la réexécution complète (tâche P4-08).

Évaluation gloutonne (ε = 0), 3 graines d'entraînement × 100 épisodes, moyenne ± écart-type. Expérience principale : politiques entraînées sur la grille initiale (`reset = 2`) ; expérience de robustesse : mêmes tables Q figées réévaluées sur la variante (`reset = 1`), sans ré-entraînement.

| Scénario | Politique | Taux de réussite | Récompense moy. | Pas moy. (réussites) |
|---|---|---:|---:|---:|
| Initiale (`reset = 2`) | Q ε fixe | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (`reset = 2`) | Q ε décroissant | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (`reset = 2`) | Aléatoire | 0,14 ± 0,05 | −102,7 | 29,2 |
| Variante (`reset = 1`) | Q ε fixe | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (`reset = 1`) | Q ε décroissant | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (`reset = 1`) | Aléatoire | 0,09 ± 0,02 | −107,6 | 33,5 |

**Lecture.** Les deux configurations d'exploration convergent vers la même politique optimale ; elles diffèrent par la vitesse d'apprentissage. En robustesse, sur la variante, la politique figée échoue depuis `S0` (0 %) et réussit depuis `S1` (100 %) : la solution existe toujours pour `S0` (détour de 12 pas), mais la politique apprise sur la référence n'a pas appris ce détour et boucle sur `A → B`.

**Extension complémentaire (hors protocole requis, historique v1).** Le notebook §8.3 ré-entraîne la configuration « ε décroissant » directement sur la variante (`reset = 1`) : réussite 100 %, récompense moyenne `+10,45`, `9,55` pas. Cette expérience est distincte de l'expérience de robustesse sans ré-entraînement et n'est pas incluse dans le tableau principal.

---

## Diagrammes

Les schémas du projet sont produits avec **Archify** ; les versions interactives sont listées dans [`docs/diagrammes/README.md`](docs/diagrammes/README.md). Les sources locales Archify (`.archify/`) ne sont pas versionnées.

**Architecture du système d'apprentissage**

![Architecture du système d'apprentissage — configuration, harnais, agent Q-learning, environnement et artefacts](docs/diagrammes/architecture-systeme-rl.svg)

**Règle de transition d'un pas (`step`)**

![Règle de transition d'un pas — blocage, transfert A vers B, déplacement et fins d'épisode](docs/diagrammes/workflow-regle-transition.svg)

**Pipeline expérimental**

![Pipeline expérimental — de la configuration JSON aux métriques, au journal CSV et à la courbe d'apprentissage](docs/diagrammes/dataflow-pipeline-experimental.svg)

**Cycle de vie d'un épisode d'entraînement**

![Cycle de vie d'un épisode — initialisation, pas en cours, réussite ou troncature](docs/diagrammes/lifecycle-episode.svg)

---

## Structure du dépôt

```text
conveyor-rl-optimization/
├── README.md                       ← présentation du projet
├── plan.md                         ← phases, jalons, risques, Definition of Done
├── tasks.md                        ← tâches priorisées et suivi
├── docs/
│   ├── cahier-des-charges.md       ← document de référence pour l'enseignant
│   ├── 01-project-charter.md
│   ├── 02-requirements.md
│   ├── 03-problem-formalization.md
│   ├── 04-environment-specification.md
│   ├── 05-learning-agent.md
│   ├── 06-experimental-protocol.md
│   ├── 07-validation-plan.md
│   ├── 08-report-and-defense.md
│   ├── 09-laboratoire-rl.md        ← conception du labo interactif (extension future)
│   ├── diagrammes/                 ← schémas Archify (SVG + HTML + README)
│   ├── open-questions.md
│   ├── traceability-matrix.md
│   └── sujet/subject.xlsx          ← énoncé original
├── adr/                            ← décisions d'architecture (ADR-001 à ADR-007, 006–007 proposés)
└── conveyor-rl-optimization_v1/    ← prototype exécutable
    ├── README.md
    ├── requirements.txt
    ├── projet_convoyeur_rl.ipynb
    ├── config/config_grille.json
    └── resultats/
        ├── courbe_apprentissage.png
        └── journal_transitions.csv
```

---

## Démarrage rapide

**Dépendances :** Python ≥ 3,10, `numpy`, `pandas`, `matplotlib`, `gymnasium`.

```bash
cd conveyor-rl-optimization_v1
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Exécution du notebook** (ou *Kernel → Restart & Run All*) :

```bash
jupyter nbconvert --to notebook --execute --inplace projet_convoyeur_rl.ipynb
```

Durée observée : environ 1 minute sur CPU. Le notebook écrit :

- `config/config_grille.json`
- `resultats/journal_transitions.csv`
- `resultats/courbe_apprentissage.png`

---

## Documentation

| Document | Contenu |
|---|---|
| [`docs/cahier-des-charges.md`](docs/cahier-des-charges.md) | **Cahier des charges** : besoin, exigences, livrables, critères d'évaluation |
| [`docs/01-project-charter.md`](docs/01-project-charter.md) | Charte : contexte, périmètre, objectifs, risques |
| [`docs/02-requirements.md`](docs/02-requirements.md) | Exigences détaillées `FR-xx` / `NFR-xx` |
| [`docs/03-problem-formalization.md`](docs/03-problem-formalization.md) | MDP, états, transitions, récompenses, solubilité |
| [`docs/04-environment-specification.md`](docs/04-environment-specification.md) | Modèle de grille, méthodologie de construction et de validation par BFS, contrats `reset` / `step`, cas limites |
| [`docs/05-learning-agent.md`](docs/05-learning-agent.md) | Q-learning, exploration, hyperparamètres |
| [`docs/06-experimental-protocol.md`](docs/06-experimental-protocol.md) | Graines, évaluation, métriques, analyses |
| [`docs/07-validation-plan.md`](docs/07-validation-plan.md) | Tests, portes d'acceptation |
| [`docs/08-report-and-defense.md`](docs/08-report-and-defense.md) | Rapport et soutenance |
| [`docs/09-laboratoire-rl.md`](docs/09-laboratoire-rl.md) | Laboratoire RL interactif : conception cible (React + FastAPI), exigences et découpage — extension future non implémentée (`OQ-19` à `OQ-23`) |
| [`docs/diagrammes/README.md`](docs/diagrammes/README.md) | Diagrammes Archify : inventaire, sources et régénération |
| [`docs/open-questions.md`](docs/open-questions.md) | Questions ouvertes et registre de vérification |
| [`docs/traceability-matrix.md`](docs/traceability-matrix.md) | Traçabilité exigence → conception → vérification |
| [`adr/`](adr/) | Décisions d'architecture : ADR-001 à ADR-005 acceptées ; ADR-006 et ADR-007 proposées pour le laboratoire futur |
| [`plan.md`](plan.md) | Plan de projet P0–P6 et jalons M0–M6 |
| [`tasks.md`](tasks.md) | Liste de tâches priorisées avec statut |
| [`conveyor-rl-optimization_v1/README.md`](conveyor-rl-optimization_v1/README.md) | Installation, exécution et résultats du prototype |

---

## Protocole expérimental (résumé)

- **Expérience principale — entraînement sur la configuration initiale (`reset = 2`)** : 2 configurations d'exploration (ε fixe `0,20` ; ε décroissant linéaire `1,00 → 0,05`) × 3 graines (`11`, `22`, `33`) × 1 500 épisodes, soit **6 runs d'entraînement** ; `α = 0,10`, `γ = 0,95`, table Q `(75 × 4)` initialisée à zéro. L'évaluation compare les deux politiques gloutonnes et la baseline aléatoire sur 100 épisodes par politique et par graine, graines `101–200`, départs identiques.
- **Expérience de robustesse — réévaluation sur la variante (`reset = 1`)** : seul le paramètre de reset change (`2 → 1`). Les **mêmes tables Q figées** et la baseline sont réévaluées avec le même protocole (100 épisodes, graines `101–200`, mêmes départs), **sans ré-entraînement**. C'est cette évaluation qui alimente la ligne « Variante » du tableau principal.
- **Expérience complémentaire (hors protocole requis)** : ré-entraînement éventuel sur la variante, présent dans le notebook v1 (§8.3), pour vérifier que la variante reste apprenable. Il ne modifie pas la comparaison principale.
- **Mise à jour Q** : distinction explicite entre `terminated` (pas de bootstrap) et `truncated` (bootstrap sur l'état suivant).
- **Baseline aléatoire** : choix uniforme parmi les 4 actions avec un flux d'actions séparé (`default_rng(10000 + graine_entraînement)`), mêmes départs et mêmes graines d'évaluation que les agents appris.
- **Métriques** : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites.
- **Journal** : 9 colonnes (`run`, `episode`, `pas`, `etat`, `action`, `recompense`, `etat_suivant`, `termine`, `tronque`) ; contrôles de plage, complétude, unicité de `(run, episode, pas)`, continuité et rejeu de la règle.

---

## Statut et feuille de route

- [x] Sujet analysé et formalisé.
- [x] Prototype v1 exécutable : environnement, entraînement, évaluation, journal, démonstration.
- [x] Documentation de conception, ADR, plan et liste de tâches.
- [ ] Cahier des charges validé avec l'enseignant (identité, dates, pondérations à compléter).
- [ ] Points ouverts vérifiés (`docs/open-questions.md`).
- [ ] Audit du prototype v1 contre la spécification gelée.
- [ ] Rapport final et soutenance.
- [ ] Laboratoire RL interactif (extension future documentée dans `docs/09-laboratoire-rl.md`, non implémentée).

---

## Limites

- Modèle volontairement simplifié : gridworld déterministe, pas un système de contrôle industriel.
- Trois graines d'entraînement seulement : pas d'inférence statistique forte.
- La condition d'échec à `−20` n'est pas définie par l'énoncé pour ce thème ; elle n'est jamais déclenchée et reste à confirmer avec l'enseignant.
- Les coordonnées de la carte, le compteur initial `0`, le tirage uniforme des départs et l'interpolation linéaire d'ε sont des **choix de conception** du prototype v1, pas des valeurs imposées par le classeur.
- Les politiques apprises sont spécifiques à cette carte et à cet encodage.
- Le prototype v1 n'a pas été réexécuté lors de la réorganisation (dépendances non installées dans l'environnement de rangement) ; ses résultats restent historiques.

---

## Références

- API Gymnasium : <https://gymnasium.farama.org/api/env/>
- Tutoriel Q-learning : <https://gymnasium.farama.org/tutorials/training_agents/frozenlake_q_learning/>
- Terminaison et troncature : <https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/>
