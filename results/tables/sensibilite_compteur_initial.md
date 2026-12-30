# Sensibilité au compteur initial (`0`, `1`, `2`)

Analyse complémentaire : le compteur initial par défaut reste `0`, mais la structure et les performances sont mesurées pour `0`, `1` et `2`.

## Distances et états atteignables

| Initial | Scénario | Distance S0 | Distance S1 | États atteignables (union S0/S1) |
|---:|---|---:|---:|---:|
| 0 | reference | 6 | 7 | 27 |
| 0 | variante | 12 | 7 | 22 |
| 1 | reference | 6 | 7 | 28 |
| 1 | variante | 12 | 7 | 24 |
| 2 | reference | 6 | 7 | 32 |
| 2 | variante | 12 | 7 | 28 |

## Performances d'évaluation

| Initial | Scénario | Politique | Réussite | Retour moyen | Pas réussis |
|---:|---|---|---:|---:|---:|
| 0 | reference | aleatoire | 0.140 | -102.70 | 29.22 |
| 0 | reference | fixe | 1.000 | 13.51 | 6.49 |
| 0 | reference | decroissant | 1.000 | 13.51 | 6.49 |
| 0 | variante | aleatoire | 0.093 | -107.61 | 33.46 |
| 0 | variante | fixe | 0.490 | -19.13 | 7.00 |
| 0 | variante | decroissant | 0.490 | -19.13 | 7.00 |
| 1 | reference | aleatoire | 0.140 | -102.70 | 29.22 |
| 1 | reference | fixe | 1.000 | 13.51 | 6.49 |
| 1 | reference | decroissant | 1.000 | 13.51 | 6.49 |
| 1 | variante | aleatoire | 0.093 | -107.61 | 33.46 |
| 1 | variante | fixe | 0.490 | -27.29 | 7.00 |
| 1 | variante | decroissant | 0.490 | -19.13 | 7.00 |
| 2 | reference | aleatoire | 0.140 | -102.70 | 29.22 |
| 2 | reference | fixe | 1.000 | 13.51 | 6.49 |
| 2 | reference | decroissant | 1.000 | 13.51 | 6.49 |
| 2 | variante | aleatoire | 0.093 | -107.61 | 33.46 |
| 2 | variante | fixe | 0.490 | -19.13 | 7.00 |
| 2 | variante | decroissant | 0.490 | -19.13 | 7.00 |
