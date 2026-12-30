# 5. Spécification de l'agent apprenant

## 5.1 Algorithme et table Q

L'agent est un **Q-learning tabulaire hors politique** (`H14`). La table stocke une estimation `Q(s, a)` pour chaque état encodé et chacune des 4 actions.

**Pourquoi cet algorithme.** Le choix est d'abord une contrainte de l'énoncé (`H14` : « entraînez une table Q »), et c'est aussi l'algorithme adapté à ce MDP : 66 états utiles × 4 actions = 264 valeurs Q utiles au plus (table directe `75 × 4 = 300` entrées, dont 36 lignes de murs) permettent une représentation exhaustive sans approximation ; l'état `(x, y, c)` est markovien ; le caractère hors politique apprend directement la politique gloutonne évaluée à `ε = 0` (`H15`) ; le bootstrap gère la troncature à 50 pas ; aucune approximation de fonction n'introduit de risque de divergence. Ses limites (passage à l'échelle, couverture des états, convergence non garantie avec `α` constant) et les alternatives écartées (SARSA, Monte Carlo, programmation dynamique, DQN, gradient de politique, bandit) sont analysées dans `adr/ADR-001` et le registre `docs/10-justification-des-choix.md` (`D-15`).

**Dimensions de la table : `Q` de forme `(75, 4)`**, initialisée à zéro :

- 25 positions × 3 valeurs de compteur (`0, 1, 2`) = 75 lignes encodées `position = x × 5 + y`, `etat = position × 3 + compteur` ;
- parmi ces 75 lignes, 9 correspondent aux trois murs (`positions 12, 16, 18` × 3 compteurs) et ne sont **jamais des états accessibles** ; 66 combinaisons portent sur des cases traversables, soit **66 × 4 = 264 valeurs Q utiles au plus** (la table directe `75 × 4 = 300` entrées en réserve 36 pour les murs) ; 27 seulement de ces états sont atteignables depuis les départs en référence (22 en variante), soit 108 puis 88 couples utiles en pratique ;
- les lignes des murs restent à zéro et ne sont jamais mises à jour ;
- 4 colonnes d'actions (`nord`, `sud`, `est`, `ouest`).

La table compacte `66 × 4` n'est pas retenue : la table directe `75 × 4` garde un identifiant de position stable et simplifie l'encodage et le débogage.

## 5.2 Hyperparamètres

| Paramètre | Valeur | Source / statut |
|---|---:|---|
| `alpha` | 0,10 | Énoncé (`H14`) |
| `gamma` | 0,95 | Énoncé (`H14`) |
| Épisodes d'entraînement | 1 500 par run et par graine | Énoncé (`H14`) |
| Graines d'entraînement | 11, 22, 33 | Énoncé (`H14`) |
| ε fixe | 0,20 | Énoncé (`H14`) |
| ε décroissant — début | 1,00 au premier épisode | Énoncé (`H14`) |
| ε décroissant — fin | 0,05 au dernier épisode | Énoncé (`H14`) |
| Interpolation d'ε | Linéaire entre les bornes | **Choix de conception** (le classeur ne donne que les bornes) |

Formule d'ε décroissant retenue, pour `ep = 0 .. 1499` :

```text
eps(ep) = eps_debut + (eps_fin - eps_debut) * ep / (n_episodes - 1)
```

soit `eps(0) = 1,00`, `eps(750) ≈ 0,525` (au milieu de l'entraînement) et `eps(1499) = 0,05`. L'interpolation linéaire signifie que l'exploration diminue d'une quantité **constante** à chaque épisode (`(0,05 − 1,00) / 1499 ≈ −0,000634`), et non de façon multiplicative : le budget d'exploration est ainsi réparti uniformément sur les 1 500 épisodes, avec les bornes exactes imposées par `H14`. Les bornes sont renvoyées exactement par `epsilon_at` (sans dérive flottante) ; les identifiants de mode sont `fixe` et `decroissant`. Choix documenté et assumé (`OQ-09` résolu, `D-18`).

## 5.3 Initialisation de la table Q et départage

**Initialisation.** `Q = np.zeros((N_STATES, 4))`, soit une matrice `(75, 4)` de zéros. Aucune valeur optimiste ni aléatoire n'est utilisée. Les lignes des murs restent à zéro.

**Sélection d'action en entraînement (politique de comportement epsilon-greedy) :**

1. tirer `u ~ Uniforme(0, 1)` avec le flux d'actions dédié à la graine ;
2. si `u < epsilon` : tirer une action uniformément parmi les **4 actions** (`rng.integers(4)`), y compris celles qui visent un mur ou le bord ;
3. sinon (exploitation) : calculer `q = Q[s]`, puis tirer uniformément une action parmi **toutes les actions maximales** :
   `a = rng.choice(np.flatnonzero(q == q.max()))`.
   Le départage aléatoire des égalités utilise le même flux d'actions dédié que l'exploration et consomme un tirage aléatoire ; cela évite qu'un ordre d'actions fixe crée un biais directionnel arbitraire, particulièrement important au début où de nombreuses valeurs Q sont égales à zéro.

Formule complète de la politique de comportement (`ε ∈ ]0, 1]`) :

```text
a_t = tirage uniforme parmi les 4 actions          avec probabilité ε
a_t = tirage uniforme parmi argmax_a Q(s_t, a)      avec probabilité 1 − ε
```

Une action tirée parmi les 4 peut viser un mur ou le bord : elle est alors exécutée et traitée comme un pas bloqué (`−4`). Aucune action n'est exclue.

**Sélection en évaluation.** La politique évaluée est gloutonne (`epsilon = 0`). En cas d'égalité, elle applique le **même départage aléatoire uniforme** parmi toutes les actions maximales : `a = rng.choice(np.flatnonzero(Q[s] == Q[s].max()))`, sur un flux d'actions d'évaluation dédié, distinct du générateur de l'environnement (`docs/06` §6.3). La politique évaluée est donc `π(s) = Uniform(argmax_a Q(s, a))`. Ce choix tranche `OQ-16` en faveur du départage aléatoire dans les deux modes et élimine le biais d'ordre d'un `argmax` déterministe. L'implémentation appelle directement `greedy_action` en évaluation, afin que le flux dédié `20000 + graine` ne consomme que les tirages de départage, sans tirage d'exploration inutile.

## 5.4 Politique epsilon-greedy et flux aléatoires

Entraînement :
- l'agent à ε fixe utilise `epsilon = 0,20` pendant tout l'entraînement ;
- l'agent à ε décroissant commence à `1,00` et diminue jusqu'à `0,05` selon l'interpolation linéaire ci-dessus ;
- chaque run `(mode, graine)` crée un environnement et une table Q neufs ;
- le flux d'actions est `np.random.default_rng(graine)` ; le flux de l'environnement est initialisé par `env.reset(seed=graine)` au premier épisode, puis réutilisé par les appels suivants (`reset(seed=None)`). Les deux flux sont séparés.

Évaluation :
- `epsilon = 0` afin que l'évaluation mesure la politique gloutonne apprise plutôt que l'exploration en cours ;
- la table Q est figée : aucune mise à jour pendant l'évaluation ;
- en cas d'égalité, tirage uniforme parmi les actions maximales avec un flux d'actions dédié `np.random.default_rng(20000 + graine_entraînement)`, recréé pour chaque évaluation de politique (politique, scénario, graine d'entraînement) et distinct du générateur de l'environnement (`docs/06` §6.3) ;
- les départs proviennent de `env.reset(seed=sd)` pour `sd` de `101` à `200`, ce qui garantit les mêmes départs pour toutes les politiques comparées.

## 5.5 Baseline aléatoire

La baseline aléatoire choisit uniformément une action parmi les **4 actions** (`rng.integers(4)`) sans consulter les valeurs Q, y compris les actions bloquées. Elle utilise :

- un flux d'actions dédié par graine d'entraînement : `np.random.default_rng(10000 + graine_entraînement)` (`offset_flux_actions = 10000`), distinct du flux de l'environnement ;
- le même environnement, les mêmes départs (`reset(seed=sd)` pour `sd = 101..200`), la même limite de 50 pas, les mêmes règles de récompense et les mêmes scénarios que les agents appris.

Dans le tableau principal, la baseline est donc évaluée trois fois (une par graine d'entraînement `11`, `22`, `33`), avec le même protocole de 100 épisodes par scénario.

## 5.6 Responsabilités de la boucle d'entraînement

La boucle d'entraînement :
1. crée un environnement `ConveyorGridEnv(RESET_INIT)` et une table Q zéros `(75, 4)` par run `(mode, graine)` ;
2. utilise deux flux aléatoires séparés : environnement (`reset(seed=graine)` au premier épisode) et actions (`default_rng(graine)`) ;
3. calcule ε selon le mode (`fixe` ou `decroissant`) ;
4. choisit l'action avec la politique ε-greedy du §5.3 ;
5. appelle `env.step(a)` ;
6. calcule la cible : `r` si `terminated`, sinon `r + gamma * max_a' Q(s', a')` (donc bootstrap conservé si `truncated`) ;
7. met à jour uniquement `Q(s, a)` visitée : `Q(s, a) ← Q(s, a) + alpha * (cible - Q(s, a))` ;
8. arrête l'épisode si `terminated` ou `truncated` ;
9. enregistre par épisode la récompense cumulée, la longueur, le succès et les transitions des 5 premiers et 5 derniers épisodes (journal CSV) ;
10. retourne la table Q, les courbes d'apprentissage et le journal.

## 5.7 Séparation des responsabilités

Garder ces composants indépendants :
- dynamique de l'environnement (`transition`, `ConveyorGridEnv`) ;
- encodage état/action (`encode`, `decode`) ;
- politique/sélection d'action (`epsilon_greedy_action`, `greedy_action`, baseline aléatoire dans `evaluation`) ;
- mise à jour Q-learning (`create_q_table`, `q_learning_target`, `update_q`) ;
- orchestration de l'entraînement (`train_q`) ;
- évaluation (`evaluate_policy`, `summarize`) ;
- journalisation et visualisation (`write_transition_journal`, `validate_transition_journal`, `visualization`).
