# Prototype v1 — Convoyeur à transfert différé

Prototype exécutable du projet : **Q-learning tabulaire** sur un **gridworld Gymnasium 5×5** avec règle de convoyeur à transfert différé.

> **Statut :** prototype historique, antérieur au gel de la spécification. Il doit être audité contre le classeur `../docs/sujet/subject.xlsx` et la spécification (`../docs/`, `../plan.md`, `../tasks.md`) avant d'être considéré comme validé.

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

## Résultats de référence (v1)

Évaluation gloutonne (ε = 0), 3 graines d'entraînement × 100 épisodes, moyenne ± écart-type.

| Scénario | Politique | Taux de réussite | Récompense moy. | Pas moy. (réussites) |
|---|---|---:|---:|---:|
| Initiale (reset = 2) | Q ε fixe | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (reset = 2) | Q ε décroissant | 1,00 ± 0,00 | +13,51 | 6,49 |
| Initiale (reset = 2) | Aléatoire | 0,14 ± 0,05 | −102,7 | 29,2 |
| Variante (reset = 1) | Q ε fixe | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (reset = 1) | Q ε décroissant | 0,49 ± 0,00 | −19,13 | 7,00 |
| Variante (reset = 1) | Aléatoire | 0,09 ± 0,02 | −107,6 | 33,5 |

**Lecture.** Les deux configurations apprennent la même politique optimale ; elles diffèrent par la vitesse d'apprentissage. Sur la variante, le départ 0 devient insoluble (0 %) tandis que le départ 1 reste à 100 % : la variante restreint le domaine des états initiaux solubles.

> Ces chiffres doivent être **régénérés** après toute modification du code, de la configuration ou de l'énoncé.

---

## Points à auditer

- Valeurs de l'énoncé (coordonnées, récompenses, temporisation, limite de 50 pas, décroissance ε, nombre d'épisodes d'évaluation) : voir `../docs/open-questions.md`.
- Alignement avec la spécification et la matrice de traçabilité : voir `../docs/traceability-matrix.md`.
- Répartition des tâches et jalons : voir `../tasks.md` et `../plan.md`.
