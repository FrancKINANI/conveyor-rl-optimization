# Analyse mesurée de la variante (`reset = 1`)

| Politique | Graine | Départ | Épisodes | Réussites | Taux | Transferts moyens |
|---|---:|---|---:|---:|---:|---:|
| aleatoire | 11 | S0 | 51 | 1 | 0.020 | n.d. |
| aleatoire | 11 | S1 | 49 | 11 | 0.224 | n.d. |
| aleatoire | 22 | S0 | 51 | 0 | 0.000 | n.d. |
| aleatoire | 22 | S1 | 49 | 8 | 0.163 | n.d. |
| aleatoire | 33 | S0 | 51 | 1 | 0.020 | n.d. |
| aleatoire | 33 | S1 | 49 | 7 | 0.143 | n.d. |
| fixe | 11 | S0 | 51 | 0 | 0.000 | 24.0 |
| fixe | 11 | S1 | 49 | 49 | 1.000 | 0.0 |
| fixe | 22 | S0 | 51 | 0 | 0.000 | 12.0 |
| fixe | 22 | S1 | 49 | 49 | 1.000 | 0.0 |
| fixe | 33 | S0 | 51 | 0 | 0.000 | 24.0 |
| fixe | 33 | S1 | 49 | 49 | 1.000 | 0.0 |
| decroissant | 11 | S0 | 51 | 0 | 0.000 | 24.0 |
| decroissant | 11 | S1 | 49 | 49 | 1.000 | 0.0 |
| decroissant | 22 | S0 | 51 | 0 | 0.000 | 24.0 |
| decroissant | 22 | S1 | 49 | 49 | 1.000 | 0.0 |
| decroissant | 33 | S0 | 51 | 0 | 0.000 | 24.0 |
| decroissant | 33 | S1 | 49 | 49 | 1.000 | 0.0 |

Épisodes appris évalués depuis `S0` en variante : 306, réussites : 0.
Nombre moyen de transferts `A → B` par épisode depuis `S0` : 22.00 (maximum 24).
La politique figée est réévaluée sans ré-entraînement ; le détour BFS de 12 pas qui évite `A` est la solution de référence.
