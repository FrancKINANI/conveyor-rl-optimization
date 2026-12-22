# Conveyor RL Optimization

**Apprentissage par renforcement pour le routage sur un convoyeur à transfert différé**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Gymnasium](https://img.shields.io/badge/Environnement-Gymnasium-green)
![Q-learning](https://img.shields.io/badge/Algorithme-Q--learning-orange)
![Statut](https://img.shields.io/badge/Statut-sp%C3%A9cification-blue)

Un robot évolue dans un **gridworld 5×5**. Pour atteindre le dépôt, il doit exploiter une règle de **transfert différé** entre deux cases `A` et `B`, gouvernée par un compteur de temporisation. Le projet compare un agent **Q-learning tabulaire** — exploration fixe ou décroissante — à une **baseline aléatoire**, sur la grille de référence et sur une variante du paramètre de temporisation.

---

## Le problème

```text
        y0   y1   y2   y3   y4
x0       .    .    .    .   S1
x1       .    .    .    .    .
x2       .    .    #    .    .
x3       D    #   S0    #    .
x4       A    .    B    .    .
```

`#` mur · `A` entrée du convoyeur · `B` sortie du convoyeur · `D` dépôt · `S0`, `S1` départs. Coordonnées `(x, y)` avec `x` ligne (haut → bas) et `y` colonne (gauche → droite), origine en haut à gauche ; `position = x × 5 + y`.

**Règle de transfert différé.**

1. Entrer sur `A` avec un compteur à `0` **téléporte** immédiatement l'agent en `B` et remet le compteur à `2`.
2. Chaque pas **sans transfert** décrémente le compteur d'un cran (plancher `0`).
3. Entrer sur `A` avec un compteur **strictement positif** ne transfère pas : l'agent peut alors traverser `A`.
4. Atteindre `D` termine l'épisode avec succès. Atteindre **50 pas** sans réussite produit une **troncature**.

**Actions bloquées.** Les quatre actions restent toujours disponibles, y compris lorsqu'elles visent un mur ou le bord de la grille : aucune action n'est masquée. Une action bloquée laisse la position inchangée, décrémente le compteur (plancher `0`), consomme un pas et reçoit la pénalité de blocage.

**Convention de récompense (additive).** L'énoncé attribue `−1` par action, `−3` supplémentaires pour un déplacement bloqué, `+20` supplémentaires en cas de réussite et `−20` supplémentaires en cas d'échec défini par le sujet. La configuration stocke ces **composantes** (`recompenses.pas`, `bloque`, `reussite`, `echec`) et le code les additionne. Valeurs effectives : `−1` pour un pas normal, `−4` pour un pas bloqué (`−1 − 3`), `+19` pour un pas de réussite (`−1 + 20`). Aucune condition d'échec n'étant définie par le sujet, la composante `−20` n'est jamais appliquée.

`S0` est enclavé (seule sortie : `B`) et l'accès au dépôt `D` depuis la ligne inférieure passe par `A`. Comme entrer sur `A` avec un compteur nul renvoie en `B`, la solution consiste à **entrer deux fois sur `A`** : une première fois pour déclencher le transfert et armer le compteur, une seconde fois pendant que le compteur est encore positif pour franchir `A` et monter vers le dépôt.

**Variante.** Après transfert, le compteur est remis à `1` au lieu de `2`. La manœuvre en deux entrées sur `A` ne fonctionne plus : depuis `S0`, le compteur retombe à `0` avant la seconde entrée sur `A`, ce qui déclenche un nouveau transfert en boucle. `S0` reste cependant **soluble** par un détour de 12 pas qui contourne `A` (vérifié par BFS) ; `S1` reste soluble en 7 pas. Une politique entraînée sur la référence n'exploite pas spontanément ce détour : l'évaluation de robustesse mesure précisément cet écart.

---

## Démarche de conception

Chaque décision est distinguée selon qu'elle est **imposée par l'énoncé** ou qu'elle relève d'un **choix d'ingénieur**, puis justifiée face à ses alternatives :

- le **Q-learning tabulaire** est imposé par l'énoncé (`H14`) et techniquement adapté : 264 valeurs Q utiles au plus (66 états × 4 actions ; table directe `75 × 4 = 300` entrées dont 36 pour les murs), état markovien discret, transitions déterministes, aucun besoin d'approximation de fonction, politique gloutonne directement apprise (hors politique) et chaque valeur vérifiable à la main (`H22`). Les alternatives (SARSA, Monte Carlo, programmation dynamique, DQN, gradient de politique, bandit) sont analysées dans [`adr/ADR-001`](adr/ADR-001-tabular-q-learning.md) ;
- les autres choix structurants — encodage d'état, table Q directe, quatre actions sans masquage, récompenses additives, carte validée par BFS, protocole d'évaluation apparié, flux aléatoires séparés, journal CSV, architecture du futur laboratoire — sont justifiés dans le **[registre des décisions](docs/10-justification-des-choix.md)** (`D-01` à `D-29`), avec pour chacun les alternatives écartées et les conséquences ;
- les points non tranchés par le classeur restent des choix signalés dans [`docs/open-questions.md`](docs/open-questions.md).

---

## Chiffres clés

| Élément | Valeur |
|---|---|
| Environnement | Grille 5×5, 3 murs, 2 départs, cases `A`, `B`, `D` — carte de référence conforme aux contraintes de l'énoncé (trajets optimaux de 6 et 7 pas en référence, 12 et 7 en variante) |
| État | `(x, y, c)` (`x` ligne, `y` colonne, `c` compteur) encodé en entier — `position = x × 5 + y`, `etat = position × 3 + compteur` (0..74) ; 22 positions non murales × 3 compteurs = 66 états utiles, soit **264 valeurs Q utiles au plus** ; table Q directe **75 × 4** (300 entrées, dont 36 pour les 9 lignes de murs jamais atteintes) ; 27 états atteignables en référence et 22 en variante |
| Actions | 4 : nord, sud, est, ouest — toutes sélectionnables, aucune exclusion des actions bloquées |
| Récompenses (composantes additives) | `−1` par action, `−3` si bloqué, `+20` si réussite, `−20` si échec du sujet. Effectif : `−1` normal, `−4` bloqué, `+19` réussite, `−21` si échec ; composante `−20` non déclenchée |
| Fin d'épisode | Réussite → `terminated` ; 50 pas → `truncated` |
| Algorithme | Q-learning tabulaire, `α = 0,10`, `γ = 0,95` |
| Exploration | ε fixe `0,20` **et** ε décroissant `1,00 → 0,05` |
| Entraînement | 1 500 épisodes × 3 graines (`11`, `22`, `33`) × 2 configurations d'exploration (sur la grille initiale uniquement) |
| Évaluation | 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines `101–200` |
| Variante | Compteur remis à `1` après transfert (au lieu de `2`) |

---

## Résultats attendus

Les résultats seront produits par l'implémentation et consignés dans le rapport. Le protocole distingue :

1. **Expérience principale** : entraînement sur la grille de référence (`reset = 2`), comparaison des politiques apprises à la baseline aléatoire ;
2. **Expérience de robustesse** : réévaluation des tables Q figées et de la baseline sur la variante (`reset = 1`), sans ré-entraînement ;
3. **Extension optionnelle** : ré-entraînement sur la variante pour vérifier qu'elle reste apprenable, présenté séparément.

Aucun chiffre n'est repris d'une exécution antérieure : les tableaux et courbes seront remplis à partir des runs reproductibles décrits dans `docs/06-experimental-protocol.md`.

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
├── README.md
├── plan.md
├── tasks.md
├── pyproject.toml
├── .gitignore
├── config/
│   └── config_grille.json          ← source unique de la configuration
├── src/
│   └── conveyor_rl/
│       ├── __init__.py
│       ├── config.py               ← chargement et validation de la configuration
│       ├── state.py                ← encodage / décodage de l'état
│       ├── transition.py           ← règle de transition pure
│       ├── environment.py          ← environnement Gymnasium
│       ├── agent.py                ← politique et mise à jour Q
│       ├── training.py             ← boucle d'entraînement
│       ├── evaluation.py           ← évaluation comparative
│       ├── validation.py           ← validation de grille et BFS
│       └── visualization.py        ← rendu et figures
├── tests/
│   ├── test_config.py
│   ├── test_state.py
│   ├── test_transition.py
│   ├── test_environment.py
│   ├── test_bfs.py
│   └── test_agent.py
├── notebooks/
│   └── projet_convoyeur_rl.ipynb   ← notebook exécutable du projet
├── experiments/
│   └── runs/                       ← runs d'entraînement et artefacts intermédiaires
├── results/
│   ├── figures/                    ← courbes et trajectoires
│   ├── tables/                     ← tableaux comparatifs
│   └── logs/                       ← journaux CSV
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
│   ├── 10-justification-des-choix.md ← registre des décisions et alternatives
│   ├── diagrammes/                 ← schémas Archify (SVG + HTML + README)
│   ├── open-questions.md
│   ├── traceability-matrix.md
│   └── sujet/subject.xlsx          ← énoncé original
└── adr/                            ← décisions d'architecture (ADR-001 à ADR-007, 006–007 proposés)
```

Le dépôt contient le **squelette** de l'implémentation : configuration, paquet `src/conveyor_rl/`, tests, notebook et dossiers de résultats. Les modules et les tests sont à compléter en P2–P4 ; aucun résultat expérimental n'est encore produit.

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
| [`docs/10-justification-des-choix.md`](docs/10-justification-des-choix.md) | Registre des décisions `D-01` à `D-29` : décision, alternatives écartées, justification, conséquences |
| [`docs/diagrammes/README.md`](docs/diagrammes/README.md) | Diagrammes Archify : inventaire, sources et régénération |
| [`docs/open-questions.md`](docs/open-questions.md) | Questions ouvertes et registre de vérification |
| [`docs/traceability-matrix.md`](docs/traceability-matrix.md) | Traçabilité exigence → conception → vérification |
| [`adr/`](adr/) | Décisions d'architecture : ADR-001 à ADR-005 acceptées (ADR-001 : justification complète du Q-learning tabulaire) ; ADR-006 et ADR-007 proposées pour le laboratoire futur |
| [`plan.md`](plan.md) | Plan de projet P0–P6 et jalons M0–M6 |
| [`tasks.md`](tasks.md) | Liste de tâches priorisées avec statut |

---

## Protocole expérimental (résumé)

- **Expérience principale — entraînement sur la configuration initiale (`reset = 2`)** : 2 configurations d'exploration (ε fixe `0,20` ; ε décroissant linéaire `1,00 → 0,05`) × 3 graines (`11`, `22`, `33`) × 1 500 épisodes, soit **6 runs d'entraînement** ; `α = 0,10`, `γ = 0,95`, table Q `(75 × 4)` initialisée à zéro. L'évaluation compare les deux politiques gloutonnes et la baseline aléatoire sur 100 épisodes par politique et par graine, graines `101–200`, départs identiques.
- **Expérience de robustesse — réévaluation sur la variante (`reset = 1`)** : seul le paramètre de reset change (`2 → 1`). Les **mêmes tables Q figées** et la baseline sont réévaluées avec le même protocole (100 épisodes, graines `101–200`, mêmes départs), **sans ré-entraînement**.
- **Expérience complémentaire (hors protocole requis)** : ré-entraînement éventuel sur la variante pour vérifier qu'elle reste apprenable. Il ne modifie pas la comparaison principale.
- **Mise à jour Q** : distinction explicite entre `terminated` (pas de bootstrap) et `truncated` (bootstrap sur l'état suivant).
- **Baseline aléatoire** : choix uniforme parmi les 4 actions avec un flux d'actions séparé (`default_rng(10000 + graine_entraînement)`), mêmes départs et mêmes graines d'évaluation que les agents appris.
- **Métriques** : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites.
- **Journal** : 9 colonnes (`run`, `episode`, `pas`, `etat`, `action`, `recompense`, `etat_suivant`, `termine`, `tronque`) ; contrôles de plage, complétude, unicité de `(run, episode, pas)`, continuité et rejeu de la règle.

---

## Statut et feuille de route

- [x] Sujet analysé et formalisé.
- [x] Spécification de l'environnement, de l'agent et du protocole.
- [x] Documentation de conception, ADR, plan et liste de tâches.
- [x] Registre des décisions et justification des choix (`docs/10`).
- [ ] Implémentation de l'environnement Gymnasium et de ses tests.
- [ ] Implémentation du Q-learning, de la baseline et du harnais expérimental.
- [ ] Exécution des 6 runs, évaluation principale et évaluation de robustesse.
- [ ] Contrôles du journal de transitions.
- [ ] Cahier des charges validé avec l'enseignant (identité, dates, pondérations à compléter).
- [ ] Points ouverts vérifiés (`docs/open-questions.md`).
- [ ] Rapport final et soutenance.
- [ ] Laboratoire RL interactif (extension future documentée dans `docs/09-laboratoire-rl.md`, non implémentée).

---

## Limites

- Modèle volontairement simplifié : gridworld déterministe, pas un système de contrôle industriel.
- Trois graines d'entraînement seulement : pas d'inférence statistique forte.
- La condition d'échec à `−20` n'est pas définie par l'énoncé pour ce thème ; elle n'est jamais déclenchée et reste à confirmer avec l'enseignant.
- Les coordonnées de la carte, le compteur initial `0`, le tirage uniforme des départs, l'interpolation linéaire d'ε et le départage aléatoire des ex æquo sont des **choix de conception**, pas des valeurs imposées par le classeur.
- Les politiques apprises sont spécifiques à cette carte et à cet encodage.

---

## Références

- API Gymnasium : <https://gymnasium.farama.org/api/env/>
- Tutoriel Q-learning : <https://gymnasium.farama.org/tutorials/training_agents/frozenlake_q_learning/>
- Terminaison et troncature : <https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/>
