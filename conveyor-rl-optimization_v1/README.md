# Prototype v1 — Convoyeur à transfert différé

Prototype exécutable du projet : **Q-learning tabulaire** sur un **gridworld Gymnasium 5×5** avec règle de convoyeur à transfert différé.

> **Statut :** prototype historique. Ses règles ont été confrontées au classeur `../docs/sujet/subject.xlsx` et à la spécification (`../docs/`, `../plan.md`, `../tasks.md`), mais il n'a pas été réexécuté depuis la réorganisation : ses résultats restent **historiques et non validés** tant que la tâche P4-08 n'a pas été réalisée.

---

## Structure

```text
conveyor-rl-optimization_v1/
├── README.md
├── requirements.txt
├── projet_convoyeur_rl.ipynb
├── config/
│   └── config_grille.json
└── resultats/
    ├── courbe_apprentissage.png
    └── journal_transitions.csv
```

| Fichier | Rôle |
|---|---|
| `projet_convoyeur_rl.ipynb` | Notebook exécutable : configuration, environnement, contrôles, entraînement, évaluation, journal, démonstration, bilan |
| `config/config_grille.json` | Configuration de la grille, des récompenses, de l'épisode, du Q-learning et de l'évaluation |
| `resultats/journal_transitions.csv` | Extrait du journal de transitions (5 premiers et 5 derniers épisodes d'entraînement par run) |
| `resultats/courbe_apprentissage.png` | Courbe d'apprentissage (taux de réussite et récompense, moyenne mobile sur 50 épisodes) |
| `requirements.txt` | Dépendances Python |

---

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python ≥ 3,10 requis. Dépendances : `numpy`, `pandas`, `matplotlib`, `gymnasium`.

> `requirements.txt` ne fixe pas encore les versions : les épingler après inspection de l'environnement local (voir `../docs/05-learning-agent.md` et `../plan.md`).

---

## Exécution

Depuis ce dossier (`conveyor-rl-optimization_v1/`) :

```bash
jupyter nbconvert --to notebook --execute --inplace projet_convoyeur_rl.ipynb
```

Ou : ouvrir le notebook et faire *Kernel → Restart & Run All*. Durée observée : environ 1 minute sur CPU.

Le notebook crée si besoin `config/` et `resultats/`, puis écrit :
- `config/config_grille.json`
- `resultats/journal_transitions.csv`
- `resultats/courbe_apprentissage.png`

> Les artefacts présents dans `resultats/` proviennent de l'exécution v1 d'origine. Ils n'ont pas été régénérés lors de la réorganisation (dépendances non installées dans l'environnement de rangement).

---

## Contenu du notebook

1. Configuration de la grille et des paramètres
2. Encodage de l'état et règle de transition
3. Environnement Gymnasium
4. Premier contrôle
5. Entraînement Q-learning (ε fixe et ε décroissant)
6. Évaluation (politiques gloutonnes vs agent aléatoire, avec et sans variante)
7. Journal des transitions (CSV) et contrôles
8. Démonstration (mise à jour Q, trajectoires, ré-entraînement sur la variante)
9. Bilan

---

## Règles et conventions implémentées

- **État** : `etat = position × 3 + compteur` (75 valeurs) ; table Q directe `75 × 4`, dont 9 lignes de murs jamais atteintes (66 combinaisons traversables, 27 atteignables depuis les départs en référence, 22 en variante).
- **Actions** : les 4 actions restent toujours sélectionnables ; une action bloquée garde la position, décrémente le compteur (plancher `0`), consomme un pas et reçoit `−4`.
- **Récompenses additives** : la configuration stocke les composantes `pas = −1`, `bloque = −3`, `reussite = +20`, `echec = −20` et le code les additionne (`r = pas + bloque si bloqué + reussite si dépôt atteint`). Effectif : `−1` normal, `−1 + (−3) = −4` bloqué, `−1 + 20 = +19` réussite. La composante `−20` n'est jamais déclenchée, aucune condition d'échec n'étant définie par le sujet.

## Résultats historiques (v1 — non revalidés)

> Ces chiffres proviennent de l'exécution d'origine du prototype v1 et n'ont pas été réexécutés ni audités depuis la réorganisation. **Aucun résultat n'est validé à ce stade.**

Évaluation gloutonne (ε = 0), 3 graines d'entraînement × 100 épisodes, moyenne ± écart-type. Expérience principale : entraînement sur la grille initiale (`reset = 2`). Expérience de robustesse : mêmes tables Q figées réévaluées sur la variante (`reset = 1`), sans ré-entraînement.

| Scénario | Politique | Taux de réussite | Récompense moy. | Pas moy. (réussites) |
|---|---|---:|---:|---:|
| Initiale (reset = 2) | Q ε fixe | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (reset = 2) | Q ε décroissant | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (reset = 2) | Aléatoire | 0,14 ± 0,05 | −102,7 | 29,2 |
| Variante (reset = 1) | Q ε fixe | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (reset = 1) | Q ε décroissant | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (reset = 1) | Aléatoire | 0,09 ± 0,02 | −107,6 | 33,5 |

**Lecture.** Les deux configurations d'exploration apprennent la même politique optimale ; elles diffèrent par la vitesse d'apprentissage. Sur la variante, la politique figée échoue depuis le départ 0 (0 %) et réussit depuis le départ 1 (100 %). Le départ 0 reste pourtant **soluble** sur la variante par un détour de 12 pas qui contourne `A` (BFS) : la politique apprise sur la référence n'a pas appris ce détour et boucle sur `A → B`.

**Extension complémentaire (hors protocole requis).** Le notebook §8.3 ré-entraîne la configuration « ε décroissant » directement sur la variante (`reset = 1`) : réussite 100 %, récompense moyenne `+10,45`, `9,55` pas (résultats historiques v1). Cette expérience est distincte de l'expérience de robustesse sans ré-entraînement.

> Ces chiffres doivent être **régénérés** après toute modification du code, de la configuration ou de l'énoncé.

---

## Points à auditer

- Valeurs de l'énoncé : règles et paramètres transcris dans `../docs/open-questions.md` ; restent à confirmer avec l'enseignant le compteur initial `0`, l'interpolation linéaire d'ε, le départage `argmax` en évaluation, la condition d'échec `−20` et le maintien de l'extension de ré-entraînement.
- Alignement avec la spécification et la matrice de traçabilité : voir `../docs/traceability-matrix.md`.
- Répartition des tâches et jalons : voir `../tasks.md` et `../plan.md`.
