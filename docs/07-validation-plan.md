# 7. Plan de validation et de tests

## 7.1 Philosophie de validation

Valider l'environnement avant l'entraînement. Une courbe d'apprentissage ne peut pas établir que la logique de transition est correcte. Une dynamique incorrecte peut tout de même produire une politique d'apparence stable.

Le prototype v1 contient déjà des **contrôles exécutés dans le notebook** (cellules indiquées ci-dessous) ; ils valent preuve historique mais ne remplacent pas des tests unitaires autonomes. La colonne « Statut » distingue l'existant de ce qui reste à écrire.

## 7.2 Tests de configuration

| Contrôle | Attendu | Preuve v1 | Statut |
|---|---|---|---|
| Dimensions de la grille | 5 × 5 | `config_grille.json` + notebook cellule 2 | Existant (v1) |
| Murs | exactement 3, uniques, pas sur cases spéciales | assertion cellule 2 (`len(WALLS) == 3`, `WALLS & specials` vide) | Existant (v1) |
| Cases spéciales | `A`, `B`, `D`, départs distincts et dans la grille | assertion cellule 2 (distinction) ; coordonnées lues dans la config | Existant (v1) — compléter le contrôle de bornes |
| Départs et cases traversables | `A`, `B`, `D`, départs hors murs | dérivé de la config ; rendu cellule 4 | Existant (v1) |
| Solubilité et longueur de trajet | chaque départ atteint `D` en 6–16 pas sur référence et variante | BFS cellule 4 (`6 <= d_init <= 16 and 6 <= d_var <= 16`), valeurs 6/7 et 12/7 | Existant (v1) |
| Récompenses centralisées | composantes lues dans la config, jamais codées en dur | `R_STEP`, `R_BLOCK`, `R_SUCCESS` lus cellule 2 ; formule cellule 6 | Existant (v1) — ajouter `echec` seulement si une condition d'échec est confirmée |

## 7.3 Tests unitaires de transition

Créer des tests déterministes pour les cas suivants ; la table de vérité de référence autour de `A` est dans `docs/04-environment-specification.md` §4.4.

| Cas | Attendu | Preuve v1 | Statut |
|---|---|---|---|
| Entrée sur `A` avec compteur `0` (référence) | `(B, 2)`, `transferred=True`, `r=−1`, non terminal | T1 (cellule 8) | Existant (v1) |
| Entrée sur `A` avec compteur `1` | `(A, 0)`, pas de transfert | T2 (cellule 8) | Existant (v1) |
| Entrée sur `A` avec compteur `2` | `(A, 1)`, pas de transfert | T3 (cellule 8) | Existant (v1) |
| Décrément `2 → 1 → 0` puis plancher | plancher à `0`, jamais négatif | T4 (cellule 8) | Existant (v1) |
| Variante après transfert | `(B, 1)` | T5 (cellule 8) | Existant (v1) |
| Sortie de `A` / déplacement ordinaire | compteur décrémenté (plancher 0) | T4, T6 ; table §4.4 | Existant (v1) — cas dédié à ajouter |
| Trajectoire complète depuis chaque départ (référence) | `terminated=True`, aucune troncature, `r_total = −len + 20` | T6 (cellule 8), 6 et 7 pas | Existant (v1) |
| Déplacement bloqué par un mur ou le bord | position inchangée, `blocked=True`, `r=−4`, 1 pas consommé | T7 (cellule 8) | Existant (v1) |
| Décrément du compteur lors d'un pas bloqué | `max(0, c−1)` | table §4.4 ; branche `blocked` de `transition` | À ajouter (`P2-04`) |
| Les quatre bords de la grille | blocage, `r=−4` | T7 couvre le bord est ; bord ouest via table §4.4 | À compléter (`P2-04`) |
| Limite de 50 pas | `truncated=True` au 50ᵉ pas seulement, `terminated=False` | T8 (cellule 8) | Existant (v1) |
| Réussite au 50ᵉ pas | `terminated=True`, `truncated=False`, `r=+19` | T9 (cellule 8) | Existant (v1) |
| Terminaison et troncature exclusives | jamais vraies simultanément | T8, T9, rejeu du journal cellule 19 | Existant (v1) |
| API Gymnasium | `reset`/`step` conformes, `check_env` OK | cellule 6 (`check_env`) | Existant (v1) |

## 7.4 Tests du Q-learning

| Contrôle | Attendu | Preuve v1 | Statut |
|---|---|---|---|
| Dimensions et initialisation de `Q` | `(75, 4)` de zéros ; 9 lignes de murs jamais visitées | `train_q` cellule 10 | Existant (v1) — test unitaire à ajouter |
| Mise à jour non terminale | `Q(s,a) ← Q + α(r + γ max Q(s',·) − Q)` | formule cellule 10 ; exemple chiffré §8.1 cellule 21 | Existant (v1) — test unitaire à ajouter |
| Mise à jour terminale (`terminated`) | cible `r`, pas de bootstrap | `target = r if term else ...` cellule 10 ; §8.1 | Existant (v1) |
| Troncature (`truncated`) | bootstrap conservé sur l'état suivant | `target = r if term else r + γ*max(...)` ; journal | Existant (v1) — test numérique à ajouter |
| Sélection gloutonne | action de valeur maximale | `greedy_policy` = `argmax(Q[s])` cellule 14 | Existant (v1) |
| Départage des égalités en entraînement | tirage uniforme parmi **toutes** les actions maximales, y compris au début | `rng.choice(np.flatnonzero(q == q.max()))` cellule 10 | Existant (v1) — test de distribution à ajouter |
| Exploration | tirage uniforme parmi les 4 actions, y compris bloquées | `rng.integers(4)` cellule 10 | Existant (v1) |
| Mise à jour localisée | seule `Q(s,a)` visitée change | `Q[s, a] = ...` cellule 10 | Existant (v1) — test unitaire à ajouter |
| Reproductibilité | même graine → mêmes journaux, même Q, mêmes évaluations | protocole §6.3 ; assertion départs identiques cellule 14 | Test de répétition à ajouter (`P3-06`) |

## 7.5 Tests d'évaluation et de journal

| Contrôle | Attendu | Preuve v1 | Statut |
|---|---|---|---|
| Mêmes départs entre politiques | listes de départs identiques par scénario/politique/graine | assertion `starts_by_policy` cellule 14 | Existant (v1) |
| Flux aléatoires séparés | actions aléatoires sur `default_rng(10000 + graine)` ; environnement sur `reset(seed=...)` | cellules 10 et 14 | Existant (v1) |
| Colonnes CSV | exactement les 9 colonnes exigées | assertion cellule 19 | Existant (v1) |
| Plages et champs manquants | `etat`/`etat_suivant` ∈ [0, 74], `action` ∈ [0, 3], aucun NaN | assertions cellule 19 | Existant (v1) |
| Unicité de la clé | `(run, episode, pas)` unique | assertion cellule 19 | Existant (v1) |
| Continuité | `etat_suivant(t) = etat(t+1)` dans un épisode | assertion cellule 19 | Existant (v1) |
| Rejeu de la règle | transition et récompense recalculées ligne à ligne avec `reset = 2` | boucle de rejeu cellule 19 | Existant (v1) |
| Indicateur final par épisode | exactement un `termine` ou `tronque` vrai par épisode | assertion cellule 19 | Existant (v1) |

## 7.6 Portes d'acceptation

**Porte A — Environnement approuvé :** tous les tests de configuration et de transition passent, y compris les cas à compléter (décrément sur blocage, autres bords).

**Porte B — Agent approuvé :** les mises à jour Q calculées à la main correspondent à la sortie du code, et les tests unitaires Q-learning passent.

**Porte C — Expérience approuvée :** notebook réexécuté de bout en bout (P4-08), 6 runs d'entraînement sur la référence, 2 scénarios évalués avec les mêmes départs, journaux et contrôles présents ; résultats historiques remplacés par les résultats revalidés.

**Porte D — Rapport approuvé :** chaque conclusion est étayée par des résultats réexécutés et les limites sont énoncées.
