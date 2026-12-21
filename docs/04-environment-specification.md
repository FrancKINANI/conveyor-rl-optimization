# 4. Spécification de l'environnement

> **Sources.** Les contraintes de grille, d'état, de récompense et de fin d'épisode proviennent de `docs/sujet/subject.xlsx` (`H7` à `H10`). Les coordonnées ci-dessous sont celles du prototype v1 : le classeur laisse le choix de la carte à condition de respecter ses contraintes ; elles sont donc un **choix de conception**, pas une transcription littérale.

## 4.1 Modèle de grille

- Dimensions : 5 lignes × 5 colonnes (`H7`).
- Exactement trois cases de mur (`H7`).
- Deux cases de départ autorisées (`H7`).
- Une case d'entrée de convoyeur `A`, une case de sortie `B` et un dépôt `D` (`H7`, `D2`).
- Chaque départ doit permettre une réussite en **6 à 16 pas** (`H7`).

**Carte du prototype v1** (coordonnées `(ligne, colonne)`, origine en haut à gauche) :

| Élément | Coordonnées | Indice `position` |
|---|---|---:|
| Murs | (2,2), (3,1), (3,3) | 12, 16, 18 |
| `A` — entrée du convoyeur | (4,0) | 20 |
| `B` — sortie du convoyeur | (4,2) | 22 |
| `D` — dépôt | (3,0) | 15 |
| Départ `S0` | (3,2) | 17 |
| Départ `S1` | (0,4) | 4 |

```text
        c0   c1   c2   c3   c4
r0       .    .    .    .   S1
r1       .    .    .    .    .
r2       .    .    #    .    .
r3       D    #   S0    #    .
r4       A    .    B    .    .
```

`S0` est enfermé dans une poche fermée par les murs `(2,2)`, `(3,1)` et `(3,3)` ; sa seule sortie est `B`. `S1` est un départ témoin dont le chemin vers `D` ne passe pas par `A`.

**Vérification des longueurs de trajet (`H7`).** Par parcours en largeur dans l'espace `(position, compteur)` (notebook, cellule 4), les plus courts chemins depuis les départs sont :

| Départ | Référence (`reset = 2`) | Variante (`reset = 1`) |
|---|---:|---:|
| `S0` `(3,2)` | 6 pas | 12 pas |
| `S1` `(0,4)` | 7 pas | 7 pas |

Les quatre valeurs sont dans la plage `6–16` et l'assertion du notebook vérifie cette contrainte pour les deux départs et les deux variantes.

## 4.2 Configuration

L'environnement reçoit un objet de configuration centralisé (`config/config_grille.json`) contenant :
- les dimensions de la grille (`grille.n = 5`) ;
- les coordonnées des murs, de `A`, `B`, du dépôt et des départs ;
- les quatre actions (`nord`, `sud`, `est`, `ouest`) ;
- les paramètres du compteur (`max = 2`, `initial = 0`, `reset_initial = 2`, `reset_variante = 1`) ;
- les composantes additives de récompense (`pas = -1`, `bloque = -3`, `reussite = 20`, `echec = -20`) avec la convention `convention = "additive"` ;
- la limite d'épisode (`max_pas = 50`) ;
- les paramètres de Q-learning et d'évaluation.

**Contrôles de configuration du prototype v1** (preuves concrètes, à compléter par des tests unitaires autonomes) :
- les murs sont exactement au nombre de trois et uniques, et aucune case spéciale ne chevauche un mur : assertion de la cellule 2 du notebook ;
- les cases spéciales (`A`, `B`, `D`, départs) sont distinctes : assertion de la cellule 2 ;
- `A`, `B`, `D` et les deux départs sont traversables : dérivé de la configuration et du rendu de la cellule 4 ;
- les deux départs atteignent le dépôt en 6 à 16 pas sur la référence et sur la variante : BFS et assertion de la cellule 4 (6/7 pas en référence, 12/7 en variante) ;
- l'API `reset`/`step` est conforme à Gymnasium : `check_env` de la cellule 6 ;
- les composantes de récompense sont lues depuis la configuration dans `step` (cellule 6) et jamais codées en dur dans `transition` ;
- le contrôle explicite des bornes de chaque coordonnée et le test des quatre bords restent à ajouter (`P2-04`, `P2-06`).

## 4.3 Contrat de reset

`reset(seed=None, options=None)` :
1. appelle `super().reset(seed=seed)` pour initialiser le générateur `self.np_random` de l'environnement ;
2. sélectionne le départ : `options["start_index"]` s'il est fourni, sinon tirage uniforme entre les deux départs avec `self.np_random.integers(2)` (choix de conception, la méthode de sélection n'étant pas imposée par `H7`/`H15`) ;
3. initialise le compteur à `0` (`compteur.initial`, choix de conception v1, voir `docs/open-questions.md` OQ-05) ;
4. remet le compteur de pas de l'épisode à `0` ;
5. renvoie `(etat, {"start_index": idx})`.

Conséquence : avec les mêmes graines d'évaluation `101..200`, toutes les politiques rencontrent exactement les mêmes départs (contrôle `assert starts_by_policy...` du notebook).

## 4.4 Contrat de step

`step(action)` :
1. valide l'identifiant d'action (`0..3`) via `action_space` ;
2. décode l'état courant en `(position, compteur)` ;
3. calcule la case adjacente visée ;
4. si la case est un mur ou hors grille : `blocked = True`, position inchangée, `compteur ← max(0, compteur − 1)` ;
5. sinon déplace la position vers la case visée ;
6. si la case visée est `A` et que le compteur **avant le pas** vaut `0` : `transferred = True`, position `← B`, `compteur ← reset_value` (`2` ou `1`) ;
7. sinon (pas de transfert) : `compteur ← max(0, compteur − 1)` ;
8. calcule la récompense additive : `r = pas + (bloque si bloqué) + (reussite si dépôt atteint)` — soit `−1` normal, `−1 + (−3) = −4` bloqué, `−1 + 20 = +19` en réussite ; la composante `echec = −20` n'est pas appliquée faute de condition d'échec définie par le sujet ;
9. incrémente le compteur de pas de l'épisode ;
10. `terminated = True` si et seulement si la position après transition est le dépôt `D` ; `truncated = (not terminated) and steps >= max_pas` ;
11. renvoie `(etat_suivant, float(reward), terminated, truncated, info)` avec `info = {"blocked": bool, "transferred": bool, "pas": int}`.

**Table de vérité des transitions autour de `A` (`A = (4,0)`).** Les récompenses indiquées sont effectives ; `reset` vaut `2` en référence et `1` en variante.

| État initial `(position, c)` | Action | Cible | Bloqué | Transféré | Position suivante | `c` suivant | `r` | `terminated` |
|---|---|---|---|---|---|---|---|---|
| `(4,1), c=0` | Ouest | `A` | Non | Oui | `B = (4,2)` | `2` (réf.) / `1` (variante) | `−1` | `False` |
| `(4,1), c=1` | Ouest | `A` | Non | Non | `A = (4,0)` | `0` | `−1` | `False` |
| `(4,1), c=2` | Ouest | `A` | Non | Non | `A = (4,0)` | `1` | `−1` | `False` |
| `(4,0), c=0` | Est | `(4,1)` | Non | Non | `(4,1)` | `0` | `−1` | `False` |
| `(4,0), c=2` | Est | `(4,1)` | Non | Non | `(4,1)` | `1` | `−1` | `False` |
| `(4,0), c=0` | Ouest | hors grille | Oui | Non | `A = (4,0)` | `0` | `−4` | `False` |
| `(4,0), c=2` | Ouest | hors grille | Oui | Non | `A = (4,0)` | `1` | `−4` | `False` |
| `(4,0), c=1` | Nord | `D = (3,0)` | Non | Non | `D = (3,0)` | `0` | `+19` | `True` |

Notes :
- Entrer sur `A` avec `c = 1` ne transfère pas et laisse l'agent sur `A` avec `c = 0` : le pas suivant qui quitte `A` ne déclenche rien, mais une nouvelle entrée ultérieure sur `A` avec `c = 0` déclenchera le transfert.
- Le transfert vers `B` ne termine jamais l'épisode (`B ≠ D`) et ne coûte qu'un seul pas (`−1`).
- Une action bloquée consomme un pas et décrémente le compteur (`H10`, `D2`).
- La table ci-dessus est vérifiée par les contrôles T1 à T9 du notebook (cellule 8).

## 4.5 Fins d'épisode

| Situation | `terminated` | `truncated` |
|---|---|---|
| Atteinte du dépôt `D` avant 50 pas | `True` | `False` |
| Atteinte du dépôt `D` au 50ᵉ pas | `True` | `False` |
| 50 actions écoulées sans atteindre `D` (y compris 50 actions bloquées) | `False` | `True` |
| Échec défini par le sujet | selon règle | selon règle — aucune condition n'est définie pour ce sujet |

La limite de 50 actions est une **troncature externe** (`H10`). La réussite est testée avant la troncature : réussir au 50ᵉ pas donne `terminated = True` et `truncated = False` (test T9). Les deux drapeaux ne sont jamais simultanément vrais dans le prototype v1.

La composante `echec = −20` n'est jamais déclenchée par la règle actuelle du convoyeur ; aucune condition d'échec propre au sujet n'est listée dans `subject.xlsx`. Ce point reste à confirmer avec l'enseignant (`OQ-02`/`OQ-16`).

## 4.6 Observation

L'observation est l'entier `etat = position × 3 + compteur`, de `0` à `74`, dans `spaces.Discrete(75)`. Le décodage `divmod(etat, 3)` redonne `(position, compteur)` ; `divmod(position, 5)` redonne `(row, column)`.

Les lignes correspondant aux murs (`36–38`, `48–50`, `54–56`) ne sont jamais atteintes par `reset` ni par `step` : ce ne sont pas des états accessibles, même si elles existent dans l'espace d'observation direct. Les diagnostics `blocked`, `transferred` et `pas` sont fournis séparément dans `info`.

## 4.7 Diagnostics

`info` expose des détails interprétables pour les tests et le débogage :
- `start_index` (dans `reset`) : `0` pour `S0`, `1` pour `S1` ;
- `blocked` (dans `step`) : déplacement bloqué par un mur ou le bord ;
- `transferred` (dans `step`) : transfert `A → B` déclenché ;
- `pas` (dans `step`) : nombre de pas consommés dans l'épisode.

Ces champs ne sont pas des entrées cachées de l'agent : la politique ne reçoit que l'état entier `s`.
