# Extension — ré-entraînement sur la variante (`reset = 1`)

Extension distincte de l'expérience de robustesse : 3 runs `decroissant` ré-entraînés sur la variante, puis évalués sur 100 épisodes par graine (graines 101–200).

| Graine | Réussite | Retour moyen | Pas réussis | S0 réussites | S0 pas | S1 réussites | S1 pas |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11 | 1.000 | 10.45 | 9.55 | 51/51 | 12.00 | 49/49 | 7.00 |
| 22 | 1.000 | 10.45 | 9.55 | 51/51 | 12.00 | 49/49 | 7.00 |
| 33 | 1.000 | 10.45 | 9.55 | 51/51 | 12.00 | 49/49 | 7.00 |

Moyenne sur les 3 graines : réussite 1.000, retour moyen 10.45, pas réussis 9.55.

Le ré-entraînement retrouve 100 % de réussite sur les deux départs : le détour BFS de 12 pas depuis `S0` est appris, sans modifier l'expérience de robustesse où les tables Q restent figées.
