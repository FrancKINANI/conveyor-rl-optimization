# 3. Formalisation du problème

> **Sources.** Les règles de transition, de récompense et de fin d'épisode sont transcrites du classeur `docs/sujet/subject.xlsx` (feuille `Sheet1`, cellules `C2`, `D2`, `E2`, `F2`, `H7` à `H10`). Les points relevant de choix de conception du projet sont signalés comme tels.

## 3.1 Interaction agent-environnement

À chaque pas de décision :
1. L'agent reçoit l'état courant `s_t`.
2. Il sélectionne une action `a_t` parmi les quatre actions cardinales.
3. L'environnement applique les règles de déplacement et de convoyeur.
4. L'environnement renvoie l'état suivant `s_(t+1)`, la récompense `r_(t+1)` et les drapeaux de fin d'épisode.
5. L'agent met à jour son estimation et sélectionne l'action suivante.

L'agent ne commande pas directement le convoyeur. Il sélectionne un déplacement cardinal ; l'environnement applique tout transfert automatique dans le cadre de la transition.

## 3.2 Définition du MDP

La tâche est représentée comme un processus de décision markovien (MDP) :

`M = (S, A, P, R, gamma)`

- `S` : ensemble des états encodés `(x, y, c)` — soit `(position, compteur)` — 75 entrées dans la table directe, dont 66 combinaisons portent sur des cases traversables (264 valeurs Q utiles au plus).
- `A` : quatre actions de déplacement cardinal.
- `P(s' | s, a)` : modèle de transition déterministe.
- `R(s, a, s')` : récompense additive définie au §3.6.
- `gamma` : facteur d'actualisation (`0,95`).

L'environnement est **déterministe par construction** : pour un état et une action fixés, l'état suivant et la récompense sont uniques. L'énoncé ne décrit aucune stochasticité ; la fonction `transition` doit rester pure et les tests T1–T9 vérifieront cette propriété.

## 3.3 Représentation de l'état

L'état est le triplet `(x, y, c)` :
- `x`, `y` : coordonnées de la case du robot dans la grille 5×5 (`x` ligne de haut en bas, `y` colonne de gauche à droite, origine en haut à gauche) ;
- `c` (ou `compteur`) `∈ {0, 1, 2}` : temporisation du convoyeur.

La temporisation doit faire partie de l'état, car deux positions identiques avec des temporisations différentes produisent des transitions différentes après la même action. L'omettre fusionnerait des situations aux dynamiques futures différentes et violerait la propriété de Markov.

**Encodage entier retenu** (`H8`) :

```text
position  = x * 5 + y                     (0..24)
etat      = position * 3 + compteur       (0..74)
```

`decode(etat)` redonne `(position, compteur)` par `divmod(etat, 3)` ; `x = position // 5` et `y = position % 5` redonnent `(x, y)`.

**Table Q directe 75 × 4 (choix de conception).** Chaque position possède un identifiant stable et la table a une forme fixe `(75, 4)`. Les trois murs occupent les positions `12`, `16` et `18`, soit **9 lignes inutilisées** (`36–38`, `48–50`, `54–56`) : ces couples position-compteur ne sont pas des états accessibles et ne sont jamais visités. Les **66 autres combinaisons** `(position traversable × compteur)` constituent les états physiquement possibles ; un parcours en largeur montre que **27 seulement sont atteignables** depuis les départs en référence (`reset = 2`) et **22** en variante (`reset = 1`). Les lignes restantes ne sont jamais visitées, ce qui est sans effet sur l'apprentissage. Une table compacte `66 × 4` serait possible, mais la table directe `75 × 4` est conservée pour la première implémentation (encodage et débogage plus simples).

**Choix de conception :** la valeur initiale du compteur est `0` (`CONFIG["compteur"]["initial"] = 0`, `config/config_grille.json`). Le classeur indique la plage `0..2` (`C2`) et le test manuel avec compteur `0` (`E2`), sans imposer explicitement la valeur de départ ; `0` est retenu comme choix de conception documenté (`OQ-05`). Une étude de sensibilité (`results/tables/sensibilite_compteur_initial*`) vérifie que les distances BFS `6/7` (référence) et `12/7` (variante) et les taux de réussite principaux restent inchangés pour `initial = 0`, `1` ou `2`.

Le compteur de pas de l'épisode ne fait pas partie de l'état : la limite de 50 actions (`H10`) est une troncature externe, pas une règle terminale dépendant du temps restant.

## 3.4 Espace d'actions

| ID | Action | Delta `(Δx, Δy)` |
|---:|---|---|
| 0 | Nord | (-1, 0) |
| 1 | Sud | (+1, 0) |
| 2 | Est | (0, +1) |
| 3 | Ouest | (0, -1) |

**Les quatre actions restent toujours sélectionnables.** Il n'y a pas de masquage des actions qui visent un mur ou sortent de la grille : l'agent peut les choisir, la transition est alors bloquée et la pénalité s'applique. C'est la lecture retenue de `H7`, `H9` et `H10` (une action bloquée garde la position et consomme un pas). Exclure ces actions de la politique serait une autre stratégie, incompatible avec la pénalité de déplacement bloqué.

## 3.5 Sémantique de transition du convoyeur

Règle appliquée par `step` et par la fonction pure `transition(state, action, reset_value, config)` (`C2`, `D2`, `E2`, `F2`, `H10`) :

1. Calculer la case visée à partir de la position courante et du delta de l'action.
2. **Blocage** : si la case visée est un mur ou sort de la grille, la position reste inchangée, le compteur devient `max(0, compteur − 1)`, la transition est marquée `blocked = True` et la récompense effective vaut `−4`.
3. **Déplacement** : sinon la position devient la case visée.
4. **Transfert** : si la case visée est `A` **et que le compteur avant le pas vaut `0`**, la position devient `B`, le compteur est rechargé à `reset_value` (`2` en référence, `1` en variante), la transition est marquée `transferred = True`. L'arrivée en `B` est immédiate et consommée par la même action, sans pas supplémentaire.
5. **Décrément** : dans tous les autres cas sans transfert — y compris entrer sur `A` avec un compteur positif, quitter `A`, ou un pas bloqué — le compteur devient `max(0, compteur − 1)`.
6. **Réussite** : après la transition, si la position est le dépôt `D`, l'épisode se termine (`terminated = True`).

**Ordre autour de `A`.** La disponibilité du convoyeur est testée avec le compteur **avant** le pas, puis le compteur est décrémenté si aucun transfert n'a eu lieu. Ainsi :
- entrer sur `A` avec un compteur `0` transfère immédiatement vers `B` et recharge le compteur ;
- entrer sur `A` avec un compteur `1` ne transfère pas : l'agent arrive sur `A`, puis le compteur passe à `0` ;
- entrer sur `A` avec un compteur `2` ne transfère pas : l'agent arrive sur `A`, puis le compteur passe à `1`.

Cette lecture est cohérente avec le test manuel `E2` (« une entrée par A avec un compteur à 1 ne transfère pas ») et la règle `D2` (« décrémenter le compteur lors de chaque pas sans transfert »). La table de vérité complète autour de `A` figure dans `docs/04-environment-specification.md` (§4.5).

## 3.6 Récompense et objectif

**Convention additive (confirmée par `H9`).** L'énoncé définit des composantes qui s'additionnent :

```text
r = r_pas + 1[bloqué] * r_bloque + 1[dépôt atteint] * r_reussite + 1[échec du sujet] * r_echec
```

avec, dans `config/config_grille.json` :

| Composante | Clé de configuration | Valeur |
|---|---|---:|
| Coût par action | `recompenses.pas` | `−1` |
| Supplément si déplacement bloqué | `recompenses.bloque` | `−3` |
| Supplément si réussite | `recompenses.reussite` | `+20` |
| Supplément si échec défini par le sujet | `recompenses.echec` | `−20` |

Valeurs effectives par pas :

| Situation | Calcul | Récompense effective |
|---|---|---:|
| Déplacement normal sans réussite | `−1` | `−1` |
| Déplacement bloqué | `−1 + (−3)` | `−4` |
| Arrivée au dépôt | `−1 + 20` | `+19` |
| Échec défini par le sujet | `−1 + (−20)` | `−21` — **non déclenché** : aucune condition d'échec n'est définie pour ce sujet |

La composante `echec = −20` reste présente dans la configuration au cas où l'enseignant préciserait une condition d'échec, mais elle n'est jamais appliquée par la règle actuelle du convoyeur. L'implémentation applique la formule additive sans terme d'échec actif, faute de condition définie : `reward = R_STEP + (R_BLOCK if blocked else 0) + (R_SUCCESS if reached else 0)`.

Le retour d'un épisode est :

`G = sum_t gamma^t * r_(t+1)`

L'agent cherche à maximiser le retour espéré. Le coût par pas favorise les trajectoires réussies plus courtes, sans compromettre l'incitation à atteindre le dépôt (`+19` net au pas terminal).

## 3.7 Q-learning

Le choix du Q-learning tabulaire — imposé par `H14` et justifié face à ses alternatives — est documenté dans `adr/ADR-001` et le registre `docs/10-justification-des-choix.md` (`D-15`).

Pour une transition non terminale :

`Q(s,a) ← Q(s,a) + alpha [r + gamma max_a' Q(s',a') - Q(s,a)]`

Pour une transition réellement terminale (`terminated = True`), l'état suivant n'a pas de valeur : pas de bootstrap.

`Q(s,a) ← Q(s,a) + alpha [r - Q(s,a)]`

Une troncature (`truncated = True`) arrête la boucle d'épisode mais l'état suivant conserve une valeur : le bootstrap `r + gamma max_a' Q(s',a')` est conservé. C'est la distinction demandée par `H14` ; elle est illustrée par un exemple de mise à jour (`scripts/demo.py`) et couverte par les tests numériques unitaires (`tests/test_agent.py`).

Paramètres : `alpha = 0,10`, `gamma = 0,95`, 1 500 épisodes par run ; table Q initialisée à zéro (`np.zeros((75, 4))`).

## 3.8 Politique

La politique de comportement pendant l'entraînement est epsilon-greedy sur les **quatre actions** (aucune exclusion) :
- avec probabilité `epsilon`, sélectionner une action au hasard uniformément parmi les 4 actions, y compris celles qui visent un mur ou le bord ;
- sinon, calculer la valeur Q maximale de l'état et sélectionner une action parmi les actions maximales ;
- départager les égalités uniformément au hasard parmi toutes les actions maximales (`greedy_action` utilise `rng.choice(np.flatnonzero(q == q.max()))` ; flux d'actions dédié en entraînement, flux distinct dédié en évaluation, `docs/06` §6.3).

Calendriers d'exploration (`H14`) :
- ε fixe : `0,20` pendant tous les épisodes ;
- ε décroissant : de `1,00` au premier épisode à `0,05` au dernier ; l'implémentation retient une interpolation linéaire (choix de conception documenté au §5.2 de `docs/05-learning-agent.md`).

Pour l'évaluation, utiliser une politique gloutonne (`epsilon = 0`) avec **le même départage aléatoire uniforme des ex æquo** qu'à l'entraînement, sur un flux aléatoire d'actions dédié et distinct de celui de l'environnement (`docs/06` §6.3). La politique évaluée est donc `π(s) = Uniform(argmax_a Q(s, a))` ; une égalité persistante produit une politique stochastique reproductible.
