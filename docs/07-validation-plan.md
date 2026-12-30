# 7. Plan de validation et de tests

## 7.1 Philosophie de validation

Valider l'environnement avant l'entraînement. Une courbe d'apprentissage ne peut pas établir que la logique de transition est correcte. Une dynamique incorrecte peut tout de même produire une politique d'apparence stable.

Les tests ci-dessous constituent le **contrat de validation de l'implémentation**. Ils doivent être écrits avant l'entraînement (NFR-04) : les tests d'environnement, d'agent, d'évaluation et de journal sont en place ; les portes A, B et C sont franchies. Les identifiants `T1` à `T9` désignent des tests de transition indépendants du code qui les exécute.

## 7.2 Tests de configuration

| Contrôle | Attendu | Test prévu | Statut |
|---|---|---|---|
| Dimensions de la grille | 5 × 5 | Test de validation de `config/config_grille.json` | Fait (`tests/test_config.py`) |
| Murs | exactement 3, uniques, pas sur cases spéciales | Test de configuration (`len(murs) == 3`, intersection avec les cases spéciales vide) | Fait (`tests/test_config.py`) |
| Cases spéciales | `A`, `B`, `D`, départs distincts et dans la grille | Test de distinction et de bornes | Fait (`tests/test_config.py`) |
| Départs et cases traversables | `A`, `B`, `D`, départs hors murs | Test dérivé de la configuration | Fait (`tests/test_config.py`) |
| Solubilité et longueur de trajet | chaque départ atteint `D` en 6–16 pas sur référence et variante | Test BFS (`6 <= d_init <= 16 and 6 <= d_var <= 16`) | Fait (`tests/test_bfs.py`) |
| Récompenses centralisées | composantes lues dans la config, jamais codées en dur | Test de configuration + revue de la fonction de transition | Fait (`tests/test_transition.py`) |
| Condition d'échec | `echec = −20` présent mais non appliqué sans règle d'échec | Test explicite : aucune transition ne produit la récompense effective `−21` (composante `−20` jamais appliquée) | Fait (`tests/test_transition.py`) |
| Encodage de l'état | bijection `(x, y, c) ↔ 0..74` avec `position = x × 5 + y`, `etat = position × 3 + c` ; rejet des booléens et hors-bornes ; entiers NumPy acceptés | `tests/test_state.py` | Fait |

## 7.3 Tests unitaires de transition

Créer des tests déterministes pour les cas suivants ; la table de vérité de référence autour de `A` est dans `docs/04-environment-specification.md` §4.5.

| Cas | Attendu | Test prévu | Statut |
|---|---|---|---|
| Entrée sur `A` avec compteur `0` (référence) | `(B, 2)`, `transferred=True`, `r=−1`, non terminal | `T1` | Fait (`tests/test_transition.py`) |
| Entrée sur `A` avec compteur `1` | `(A, 0)`, pas de transfert | `T2` | Fait (`tests/test_transition.py`) |
| Entrée sur `A` avec compteur `2` | `(A, 1)`, pas de transfert | `T3` | Fait (`tests/test_transition.py`) |
| Décrément `2 → 1 → 0` puis plancher | plancher à `0`, jamais négatif | `T4` | Fait (`tests/test_transition.py`) |
| Variante après transfert | `(B, 1)` | `T5` | Fait (`tests/test_transition.py`) |
| Sortie de `A` / déplacement ordinaire | compteur décrémenté (plancher 0) | Test dédié complémentaire à `T4` | Fait (`tests/test_transition.py`) |
| Trajectoire complète depuis chaque départ (référence) | `terminated=True`, aucune troncature, `r_total = −len + 20` | `T6`, 6 et 7 pas | Fait (`tests/test_transition.py`, `tests/test_environment.py`) |
| Déplacement bloqué par un mur ou le bord | position inchangée, `blocked=True`, `r=−4`, 1 pas consommé | `T7` | Fait (`tests/test_transition.py`, `tests/test_environment.py`) |
| Décrément du compteur lors d'un pas bloqué | `max(0, c−1)` | Test unitaire avec `c > 0` | Fait (`tests/test_transition.py`) |
| Les quatre bords de la grille | blocage, `r=−4` | Extension de `T7` aux quatre bords | Fait (`tests/test_transition.py`) |
| Limite de 50 pas | `truncated=True` au 50ᵉ pas seulement, `terminated=False` | `T8` | Fait (`tests/test_environment.py`) |
| Réussite au 50ᵉ pas | `terminated=True`, `truncated=False`, `r=+19` | `T9` | Fait (`tests/test_environment.py`) |
| Terminaison et troncature exclusives | jamais vraies simultanément | Assertion sur `T8`, `T9` et le journal | Fait (`tests/test_environment.py`, `tests/test_evaluation.py`) |
| API Gymnasium | `reset`/`step` conformes, `check_env` OK | Test d'API Gymnasium | Fait (`tests/test_environment.py`) |

## 7.4 Tests du Q-learning

| Contrôle | Attendu | Test prévu | Statut |
|---|---|---|---|
| Dimensions et initialisation de `Q` | `(75, 4)` de zéros ; 9 lignes de murs jamais visitées | Test d'initialisation | Fait (`tests/test_agent.py`) |
| Mise à jour non terminale | `Q(s,a) ← Q + α(r + γ max Q(s',·) − Q)` | Test numérique avec valeurs calculées à la main | Fait (`tests/test_agent.py`) |
| Mise à jour terminale (`terminated`) | cible `r`, pas de bootstrap | Test numérique | Fait (`tests/test_agent.py`) |
| Troncature (`truncated`) | bootstrap conservé sur l'état suivant | Test numérique | Fait (`tests/test_agent.py`) |
| Sélection gloutonne | action de valeur maximale ; en cas d'égalité, tirage uniforme parmi **toutes** les actions maximales | Test de politique gloutonne | Fait (`tests/test_agent.py`) |
| Départage des égalités (entraînement et évaluation) | tirage uniforme parmi les actions maximales, y compris au début ; flux dédié `20000 + graine` en évaluation | Test de distribution et test de reproductibilité | Fait (`tests/test_agent.py`, `tests/test_evaluation.py`) |
| Exploration | tirage uniforme parmi les 4 actions, y compris bloquées | Test de distribution | Fait (`tests/test_agent.py`) |
| Mise à jour localisée | seule `Q(s,a)` visitée change | Test unitaire | Fait (`tests/test_agent.py`) |
| Reproductibilité | même graine → mêmes journaux, même Q, mêmes évaluations | Test de répétition | Fait (`tests/test_agent.py`, `tests/test_evaluation.py`) ; pipeline complet rejoué à l'identique (P4-08) |

## 7.5 Tests d'évaluation et de journal

| Contrôle | Attendu | Test prévu | Statut |
|---|---|---|---|
| Mêmes départs entre politiques | listes de départs identiques par scénario/politique/graine | Assertion sur les évaluations | Fait (`tests/test_evaluation.py`) |
| Flux aléatoires séparés | actions baseline sur `default_rng(10000 + graine)` ; environnement sur `reset(seed=...)` ; départage en évaluation sur `default_rng(20000 + graine)` | Test de reproductibilité | Fait (`tests/test_environment.py`, `tests/test_agent.py`, `tests/test_evaluation.py`) |
| Colonnes CSV | exactement les 9 colonnes exigées | Test du schéma du journal | Fait (`tests/test_evaluation.py`) |
| Plages et champs manquants | `etat`/`etat_suivant` ∈ [0, 74], `action` ∈ [0, 3], aucun NaN | Test de validation du journal | Fait (`tests/test_evaluation.py`) |
| Unicité de la clé | `(run, episode, pas)` unique | Test de validation du journal | Fait (`tests/test_evaluation.py`) |
| Continuité | `etat_suivant(t) = etat(t+1)` dans un épisode | Test de validation du journal | Fait (`tests/test_evaluation.py`) |
| Rejeu de la règle | transition et récompense recalculées ligne à ligne avec `reset = 2` | Test de rejeu | Fait (`tests/test_evaluation.py`) |
| Indicateur final par épisode | exactement un `termine` ou `tronque` vrai par épisode | Test de validation du journal | Fait (`tests/test_evaluation.py`) |

## 7.6 Portes d'acceptation

**Porte A — Environnement approuvé (franchie) :** tous les tests de configuration, de transition, de BFS et d'environnement passent, y compris les cas de décrément sur blocage, les quatre bords, `T8`, `T9` et `check_env`.

**Porte B — Agent approuvé (franchie) :** les mises à jour Q calculées à la main correspondent à la sortie du code, et les tests unitaires Q-learning passent (`tests/test_agent.py`).

**Porte C — Expérience approuvée (franchie) :** 6 runs d'entraînement sur la référence, 2 scénarios évalués avec les mêmes départs, journaux et contrôles présents ; résultats reproductibles à graines égales (pipeline rejoué à l'identique, P4-08).

**Porte D — Rapport approuvé (franchie) :** chaque conclusion est étayée par des résultats mesurés et les limites sont énoncées (`rapport.md`, notebook exécuté, `scripts/demo.py`, fiche `docs/08` §8.4, 192 tests passants, y compris les tests d'intégration du harnais pour l'extension et la sensibilité au compteur initial).
