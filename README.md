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

Le départ `S0` est enfermé dans une poche dont la seule sortie est `B`. La solution consiste à **entrer deux fois sur `A`** : une première fois pour déclencher le transfert et armer le compteur, une seconde fois pendant que le compteur est encore positif pour franchir `A` et rejoindre le dépôt.

**Variante.** Après transfert, le compteur est remis à `1` au lieu de `2`. Depuis `S0`, il retombe à `0` avant la seconde entrée sur `A` : `S0` devient **insoluble**, tandis que `S1` reste soluble. Le taux de réussite global attendu tombe donc autour de **50 %**.

---

## Chiffres clés

| Élément | Valeur |
|---|---|
| Environnement | Grille 5×5, 3 murs, 2 départs, cases `A`, `B`, `D` |
| État | `(position, compteur)` encodé en entier — `etat = position × 3 + compteur`, 75 états |
| Actions | 4 : nord, sud, est, ouest |
| Récompenses | `−1` par pas, `−3` si déplacement bloqué, `+20` si réussite, `−20` si échec du sujet (non déclenché ici) |
| Fin d'épisode | Réussite → `terminated` ; 50 pas → `truncated` |
| Algorithme | Q-learning tabulaire, `α = 0,10`, `γ = 0,95` |
| Exploration | ε fixe `0,20` **et** ε décroissant `1,00 → 0,05` |
| Entraînement | 1 500 épisodes × 3 graines (`11`, `22`, `33`) × 2 configurations |
| Évaluation | 3 politiques × 2 scénarios × 3 graines × 100 épisodes, graines `101–200` |
| Variante | Compteur remis à `1` après transfert (au lieu de `2`) |

---

## Résultats de référence (prototype v1)

Évaluation gloutonne (ε = 0), 3 graines d'entraînement × 100 épisodes, moyenne ± écart-type.

| Scénario | Politique | Taux de réussite | Récompense moy. | Pas moy. (réussites) |
|---|---|---:|---:|---:|
| Initiale (`reset = 2`) | Q ε fixe | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (`reset = 2`) | Q ε décroissant | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (`reset = 2`) | Aléatoire | 0,14 ± 0,05 | −102,7 | 29,2 |
| Variante (`reset = 1`) | Q ε fixe | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (`reset = 1`) | Q ε décroissant | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (`reset = 1`) | Aléatoire | 0,09 ± 0,02 | −107,6 | 33,5 |

**Lecture.** Les deux configurations d'exploration convergent vers la même politique optimale ; elles diffèrent par la vitesse d'apprentissage. Sur la variante, `S0` chute à 0 % et `S1` reste à 100 % : la variante ne supprime pas toute solution, elle en restreint le domaine.

> Résultats du prototype v1, non réexécutés après la réorganisation du dépôt. Ils doivent être régénérés après toute modification du code ou de la configuration.

---

## Diagrammes

Les schémas du projet sont produits avec **Archify** ; les versions interactives et les sources sont listées dans [`docs/diagrammes/README.md`](docs/diagrammes/README.md).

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
│   ├── diagrammes/                 ← schémas Archify (SVG + HTML + README)
│   ├── open-questions.md
│   ├── traceability-matrix.md
│   └── sujet/subject.xlsx          ← énoncé original
├── adr/                            ← décisions d'architecture (ADR-001 à ADR-005)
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
| [`docs/04-environment-specification.md`](docs/04-environment-specification.md) | Contrats `reset` / `step` et cas limites |
| [`docs/05-learning-agent.md`](docs/05-learning-agent.md) | Q-learning, exploration, hyperparamètres |
| [`docs/06-experimental-protocol.md`](docs/06-experimental-protocol.md) | Graines, évaluation, métriques, analyses |
| [`docs/07-validation-plan.md`](docs/07-validation-plan.md) | Tests, portes d'acceptation |
| [`docs/08-report-and-defense.md`](docs/08-report-and-defense.md) | Rapport et soutenance |
| [`docs/diagrammes/README.md`](docs/diagrammes/README.md) | Diagrammes Archify : inventaire, sources et régénération |
| [`docs/open-questions.md`](docs/open-questions.md) | Questions ouvertes et registre de vérification |
| [`docs/traceability-matrix.md`](docs/traceability-matrix.md) | Traçabilité exigence → conception → vérification |
| [`adr/`](adr/) | Cinq décisions d'architecture justifiées |
| [`plan.md`](plan.md) | Plan de projet P0–P6 et jalons M0–M6 |
| [`tasks.md`](tasks.md) | Liste de tâches priorisées avec statut |
| [`conveyor-rl-optimization_v1/README.md`](conveyor-rl-optimization_v1/README.md) | Installation, exécution et résultats du prototype |

---

## Protocole expérimental (résumé)

- **Entraînement** : 2 configurations d'exploration × 3 graines × 1 500 épisodes ; `α = 0,10`, `γ = 0,95`, table Q `(75 × 4)` initialisée à zéro.
- **Mise à jour Q** : distinction explicite entre `terminated` (pas de bootstrap) et `truncated` (bootstrap sur l'état suivant).
- **Évaluation** : tables Q figées, politiques gloutonnes (ε = 0) comparées à un agent aléatoire ; 100 épisodes par politique et par graine d'entraînement ; graines d'évaluation `101–200` ; départs identiques pour toutes les politiques ; flux d'actions séparé pour l'agent aléatoire.
- **Métriques** : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites.
- **Variante** : seul le paramètre de reset change (`2 → 1`) ; les politiques figées sont réévaluées sans ré-entraînement. Le ré-entraînement sur la variante est une extension séparée.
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

---

## Limites

- Modèle volontairement simplifié : gridworld déterministe, pas un système de contrôle industriel.
- Trois graines d'entraînement seulement : pas d'inférence statistique forte.
- La condition d'échec à `−20` n'est pas définie par l'énoncé pour ce thème ; elle n'est jamais déclenchée.
- Les politiques apprises sont spécifiques à cette carte et à cet encodage.
- Le prototype v1 n'a pas été réexécuté lors de la réorganisation (dépendances non installées dans l'environnement de rangement).

---

## Références

- API Gymnasium : <https://gymnasium.farama.org/api/env/>
- Tutoriel Q-learning : <https://gymnasium.farama.org/tutorials/training_agents/frozenlake_q_learning/>
- Terminaison et troncature : <https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/>
