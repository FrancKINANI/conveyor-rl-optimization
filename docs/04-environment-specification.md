# 4. Spécification de l'environnement

> **Sources.** Les contraintes de grille, d'état, de récompense et de fin d'épisode proviennent de `docs/sujet/subject.xlsx` (`H7` à `H10`). Les coordonnées ci-dessous sont celles de la carte de référence : le classeur laisse le choix de la carte à condition de respecter ses contraintes ; elles sont donc un **choix de conception**, pas une transcription littérale.

## 4.1 Modèle de grille

- Dimensions : 5 lignes × 5 colonnes (`H7`).
- Exactement trois cases de mur (`H7`).
- Deux cases de départ autorisées (`H7`).
- Une case d'entrée de convoyeur `A`, une case de sortie `B` et un dépôt `D` (`H7`, `D2`).
- Chaque départ doit permettre une réussite en **6 à 16 pas** (`H7`).

**Carte de référence** (coordonnées `(x, y)` : `x` ligne de haut en bas, `y` colonne de gauche à droite, origine en haut à gauche ; `position = x × 5 + y`) :

| Élément | Coordonnées | Indice `position` |
|---|---|---:|
| Murs | (2,2), (3,1), (3,3) | 12, 16, 18 |
| `A` — entrée du convoyeur | (4,0) | 20 |
| `B` — sortie du convoyeur | (4,2) | 22 |
| `D` — dépôt | (3,0) | 15 |
| Départ `S0` | (3,2) | 17 |
| Départ `S1` | (0,4) | 4 |

```text
        y0   y1   y2   y3   y4
x0       .    .    .    .   S1
x1       .    .    .    .    .
x2       .    .    #    .    .
x3       D    #   S0    #    .
x4       A    .    B    .    .
```

`S0` est enfermé dans une poche fermée par les murs `(2,2)`, `(3,1)` et `(3,3)` ; sa seule sortie est `B`. `S1` est un départ témoin dont le chemin vers `D` ne passe pas par `A`.

La construction de cette carte (contraintes du sujet, choix de conception et validation par BFS) est détaillée en §4.2.

**Vérification des longueurs de trajet (`H7`).** Par parcours en largeur dans l'espace `(position, compteur)`, les plus courts chemins depuis les départs sont :

| Départ | Référence (`reset = 2`) | Variante (`reset = 1`) |
|---|---:|---:|
| `S0` `(3,2)` | 6 pas | 12 pas |
| `S1` `(0,4)` | 7 pas | 7 pas |

Les quatre valeurs sont dans la plage `6–16` ; le test BFS vérifie cette contrainte pour les deux départs et les deux variantes (`tests/test_bfs.py`).

## 4.2 Méthodologie de conception et de validation de la grille

La carte de référence n'est pas donnée dans le sujet : c'est une **construction** qui doit satisfaire les contraintes de l'énoncé. Cette section explique comment elle a été choisie et comment sa validité a été vérifiée. La même démarche devra être appliquée à toute grille modifiée dans le futur laboratoire interactif (voir §4.2.8 et `docs/09-laboratoire-rl.md`).

### 4.2.1 Trois niveaux à distinguer

| Niveau | Contenu | Statut |
|---|---|---|
| Contraintes imposées par le sujet | Grille 5×5, exactement trois murs, deux départs, convoyeur `A → B` avec transfert si compteur `0` puis réinitialisation à `2` (variante : `1`), dépôt `D`, réussite en 6 à 16 pas depuis chaque départ (`H7`, `D2`, `F2`) | **Imposé** par `subject.xlsx` |
| Choix de conception | Coordonnées des murs, de `A`, `B`, `D`, `S0` et `S1` ; compteur initial `0` | **Libre**, documenté (`OQ-01`, `OQ-05`) |
| Validation | Vérification que les deux départs permettent une réussite en 6–16 pas, sur la référence et sur la variante, par recherche de plus court chemin | **Calculée**, reproductible par BFS |

Cette séparation évite de présenter les coordonnées comme si elles étaient dictées par l'énoncé, et rend explicite ce qui relève de notre conception.

### 4.2.2 Contraintes imposées par le sujet

- Grille **5 × 5** ;
- **exactement trois** murs ;
- **deux** positions de départ ;
- une case d'entrée de convoyeur `A`, une case de sortie `B`, un dépôt `D` ;
- chaque départ doit permettre une réussite en **6 à 16 pas** ;
- quatre actions cardinales, déplacement bloqué conservant la position et consommant un pas, récompenses additives (`H7`–`H10`) ;
- transfert `A → B` si le compteur avant le pas vaut `0`, puis compteur réinitialisé à `2` ; décrément à chaque pas sans transfert ; variante `F2` : réinitialisation à `1` (`D2`, `F2`).

Le classeur ne fixe aucune coordonnée : il laisse le concepteur choisir la carte sous ces contraintes.

### 4.2.3 Méthode de choix des positions

Les positions ont été choisies pour obtenir deux départs aux rôles contrastés et rendre le convoyeur déterminant pour l'un d'eux :

1. **Placer le convoyeur et le dépôt.** `A = (4,0)` et `B = (4,2)` occupent la ligne du bas (`x = 4`), séparés par `(4,1)` ; `D = (3,0)` est placé directement au nord de `A`. Entrer sur `A` avec un compteur à `0` téléporte donc vers `B`, et la sortie finale vers le dépôt se fait depuis `A` par un pas au nord.
2. **Construire un départ dépendant du convoyeur : `S0 = (3,2)`.** `S0` est placé juste au nord de `B`. Trois murs — `(2,2)`, `(3,1)` et `(3,3)` — ferment ses accès nord, ouest et est : **sa seule sortie est `B`**. Pour atteindre `D`, l'agent doit ensuite manœuvrer autour de `A` et exploiter la temporisation du convoyeur.
3. **Construire un départ témoin : `S1 = (0,4)`.** `S1` est placé dans le coin opposé, avec un chemin direct vers `D` qui contourne `A` et `B`. Il sert de référence pour mesurer si l'effet de la variante dépend du départ.
4. **Ajuster les murs.** Les trois murs sont exactement ceux nécessaires pour fermer la poche de `S0`, sans bloquer le détour oriental utilisé lorsque le reset passe de `2` à `1`.

Laisser `(4,1)` libre entre `B` et `A` est essentiel : c'est le passage qui permet de revenir de `B` vers `A` et de rejouer l'entrée sur `A` après décrément du compteur.

### 4.2.4 Règles utilisées pour simuler les déplacements

La validation utilise **exactement la fonction de transition spécifiée** (§4.5), pas une règle simplifiée. Pour un état `(position, compteur)` et une action :

1. calculer la case cible ; si elle est hors grille ou mur, la position reste inchangée, le compteur devient `max(0, compteur − 1)` et le pas est compté ;
2. sinon déplacer la position sur la cible ; si la cible est `A` et que le compteur **avant le pas** vaut `0`, la position devient `B` et le compteur est remis à `reset` (`2` référence, `1` variante) ;
3. sinon (pas de transfert), le compteur devient `max(0, compteur − 1)` ;
4. la réussite est atteinte lorsque la position vaut `D` ; une action coûte toujours **un pas**, qu'elle soit bloquée, transférée ou ordinaire ;
5. l'état initial est `(départ, compteur initial 0)`.

La recherche est menée dans le graphe d'états `(position, compteur)` (75 états encodés, dont 66 sur cases traversables), chaque arête correspondant à une action de coût `1`. La limite de 50 pas n'intervient pas dans le calcul des plus courts chemins puisqu'ils durent au plus 12 pas.

### 4.2.5 Recherche BFS et vérification des distances minimales

Le plus court chemin est calculé par **parcours en largeur** (BFS, file FIFO) depuis `(départ, 0)` :

- chaque état visité est mémorisé avec sa distance ; un état n'est enfilé qu'une fois ;
- les quatre actions sont explorées, y compris les actions bloquées (elles coûtent un pas et peuvent décrémenter le compteur) ;
- le premier état dont la position est `D` donne la **distance minimale** ;
- le parcours est exhaustif sur les états atteignables : il trouve une solution si et seulement si le départ est soluble.

Le module `src/conveyor_rl/validation.py` implémente ce parcours ; `tests/test_bfs.py` le vérifie sous les deux valeurs de reset et contrôle `6 <= d_init <= 16 and 6 <= d_var <= 16`. Sur la carte de référence, il donne **27 états atteignables** en référence (`reset = 2`) et **22** en variante (`reset = 1`), sur les 66 combinaisons traversables.

### 4.2.6 Résultats obtenus

| Configuration | `S0` `(3,2)` | `S1` `(0,4)` | Contrainte `6–16` |
|---|---:|---:|---|
| Référence — compteur après transfert `2` | **6 pas** | **7 pas** | Respectée |
| Variante — compteur après transfert `1` | **12 pas** | **7 pas** | Respectée ; solution toujours possible (`H16`) |

Chemins minimaux (actions `N` nord, `S` sud, `E` est, `O` ouest) :

- **`S0`, référence (6 pas)** : `S, O, O, O, O, N`. Le troisième pas (`(4,1) → A` avec compteur `0`) déclenche le transfert vers `B` (compteur remis à `2`) ; les pas suivants ramènent à `A` avec un compteur positif, puis `N` atteint `D`.
- **`S0`, variante (12 pas)** : `S, E, E, N, N, N, O, O, O, S, O, S`. La manœuvre en deux entrées sur `A` boucle désormais (`A → B` avec compteur `1`, retour `(4,1)` à `0`, nouveau transfert) ; le BFS trouve un **détour par l'est et le nord** qui évite `A`.
- **`S1`, référence et variante (7 pas)** : `S, O, O, O, S, O, S`, chemin direct vers `D` sans passer par `A` ni `B`.

### 4.2.7 Hypothèses retenues et portée

- **Coordonnées** : choix de conception (`OQ-01`), pas une donnée du sujet.
- **Compteur initial `0`** (`OQ-05`, choix documenté) : l'étude de sensibilité `0/1/2` (`results/tables/sensibilite_compteur_initial*`) montre que les distances restent `6/7` en référence et `12/7` en variante ; les états atteignables (union des départs) passent à `27/28/32` en référence et `22/24/28` en variante. La validation `6–16` ne dépend donc pas de cette hypothèse sur cette carte, et les taux de réussite principaux restent identiques.
- **Contrainte `6–16`** : interprétée comme la longueur du plus court chemin sous les règles de transition (`OQ-13`).
- **Variante** : seul le reset change (`2 → 1`) ; les deux départs restent solubles, `S0` en 12 pas par un itinéraire différent.
- **Portée** : ces résultats valident la carte de référence, pas une carte arbitraire. Toute modification des murs ou des cases spéciales exige un nouveau BFS.

### 4.2.8 Application au futur laboratoire interactif

Le laboratoire interactif (dashboard React + backend FastAPI) n'est pas implémenté dans ce rendu ; il reste décrit comme extension future P7 dans `docs/09-laboratoire-rl.md`. Sa grille est **fixe 5×5** (`OQ-19` tranchée). Lorsqu'il permettra de déplacer les murs et les cases, **chaque nouvelle grille devra être validée avant de lancer un entraînement**, côté backend avec le moteur RL partagé ; le frontend ne réimplémente jamais ces règles :

1. validation syntaxique : grille 5×5, nombre de murs, coordonnées dans les bornes, cases distinctes, pas de chevauchement mur/case spéciale (LAB-FR-01, LAB-FR-03) ;
2. BFS sur les deux départs et les deux valeurs de reset : réussite possible, distance minimale, avertissement ou refus si un départ est insoluble ;
3. en mode « sujet strict » (défaut), contrôle bloquant des 3 murs uniques, des 2 départs solubles en `6–16` pas en référence (`reset = 2`) et en variante (`reset = 1`), des cases `A`/`B`/`D` distinctes et traversables, des récompenses additives `−1/−3/+20/−20`, du compteur max `2` et de la limite de 50 pas ; en mode libre, contrôles techniques et avertissements BFS, avec mention explicite « hors sujet » (`OQ-23` tranchée) ;
4. refus de lancer un run si la validation échoue ; sinon, la configuration validée, le mode et les distances BFS sont enregistrés avec le run (`ADR-006`, `ADR-007`).

## 4.3 Configuration

L'environnement reçoit un objet de configuration centralisé (`config/config_grille.json`) contenant :
- les dimensions de la grille (`grille.n = 5`) ;
- les coordonnées des murs, de `A`, `B`, du dépôt et des départs ;
- les quatre actions (`nord`, `sud`, `est`, `ouest`) ;
- les paramètres du compteur (`max = 2`, `initial = 0`, `reset_initial = 2`, `reset_variante = 1`) ;
- les composantes additives de récompense (`pas = -1`, `bloque = -3`, `reussite = 20`, `echec = -20`) avec la convention `convention = "additive"` ;
- la limite d'épisode (`max_pas = 50`) ;
- les paramètres de Q-learning et d'évaluation.

**Représentation JSON.** Les coordonnées sont des paires `[x, y]` dans la convention de §4.1. Le fichier de référence contient les sections `grille`, `actions`, `compteur`, `recompenses`, `episode`, `q_learning` et `evaluation` ; `q_learning.graines_entrainement` vaut `[11, 22, 33]` et `evaluation.graines` énumère `101..200`. Les flux d'actions de la baseline et du départage en évaluation sont déclarés par `evaluation.offset_flux_actions = 10000` et `evaluation.offset_flux_departage = 20000`.

**Contrôles de configuration et d'environnement** (tests unitaires) :
- les murs sont exactement au nombre de trois et uniques, et aucune case spéciale ne chevauche un mur : test de configuration ;
- les cases spéciales (`A`, `B`, `D`, départs) sont distinctes et dans les bornes : test de configuration ;
- `A`, `B`, `D` et les deux départs sont traversables : test dérivé de la configuration ;
- les deux départs atteignent le dépôt en 6 à 16 pas sur la référence et sur la variante : test BFS (6/7 pas en référence, 12/7 en variante) ;
- l'API `reset`/`step` est conforme à Gymnasium : test `check_env` ;
- les composantes de récompense sont lues depuis la configuration dans `step` et jamais codées en dur dans `transition` ;
- les contrôles de configuration (dimensions, murs, cases spéciales, bornes, unicité) et les tests de transition (dont les quatre bords et le décrément sur pas bloqué) sont couverts par `tests/test_config.py` et `tests/test_transition.py` ; le BFS et l'API Gymnasium sont couverts par `tests/test_bfs.py` et `tests/test_environment.py` (`P2-03`, `P2-06`, `P2-07`).

## 4.4 Contrat de reset

`reset(seed=None, options=None)` :
1. appelle `super().reset(seed=seed)` pour initialiser le générateur `self.np_random` de l'environnement ;
2. sélectionne le départ : `options["start_index"]` s'il est fourni, sinon tirage uniforme entre les deux départs avec `self.np_random.integers(2)` (choix de conception, la méthode de sélection n'étant pas imposée par `H7`/`H15`) ;
3. initialise le compteur à `0` (`compteur.initial`, choix de conception, voir `docs/open-questions.md` OQ-05) ;
4. remet le compteur de pas de l'épisode à `0` ;
5. renvoie `(etat, {"start_index": idx})`.

Conséquence : avec les mêmes graines d'évaluation `101..200`, toutes les politiques rencontrent exactement les mêmes départs ; un test vérifiera l'égalité des listes de départs.

## 4.5 Contrat de step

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
- La table ci-dessus est vérifiée par les tests T1 à T7 (`tests/test_transition.py`) ; les tests T8 et T9 et le contrat Gymnasium sont vérifiés par `tests/test_environment.py`.

## 4.6 Fins d'épisode

| Situation | `terminated` | `truncated` |
|---|---|---|
| Atteinte du dépôt `D` avant 50 pas | `True` | `False` |
| Atteinte du dépôt `D` au 50ᵉ pas | `True` | `False` |
| 50 actions écoulées sans atteindre `D` (y compris 50 actions bloquées) | `False` | `True` |
| Échec défini par le sujet | selon règle | selon règle — aucune condition n'est définie pour ce sujet |

La limite de 50 actions est une **troncature externe** (`H10`). La réussite est testée avant la troncature : réussir au 50ᵉ pas donne `terminated = True` et `truncated = False` (test T9). Les deux drapeaux ne sont jamais simultanément vrais dans l'implémentation.

La composante `echec = −20` n'est jamais déclenchée par la règle actuelle du convoyeur ; aucune condition d'échec propre au sujet n'est listée dans `subject.xlsx`. Choix documenté (`OQ-17` résolu) : ne pas inventer de condition d'échec ; la troncature à 50 pas reste une fin externe sans `−20` et conserve le bootstrap Q-learning.

## 4.7 Observation

L'observation est l'entier `etat = position × 3 + compteur`, de `0` à `74`, dans `spaces.Discrete(75)`, avec `position = x × 5 + y` (`x` ligne, `y` colonne). Le décodage `divmod(etat, 3)` redonne `(position, compteur)` ; `x = position // 5` et `y = position % 5` redonnent `(x, y)` (`divmod(position, 5)` donne `(x, y)`).

Les lignes correspondant aux murs (`36–38`, `48–50`, `54–56`) ne sont jamais atteintes par `reset` ni par `step` : ce ne sont pas des états accessibles, même si elles existent dans l'espace d'observation direct. Les diagnostics `blocked`, `transferred` et `pas` sont fournis séparément dans `info`.

## 4.8 Diagnostics

`info` expose des détails interprétables pour les tests et le débogage :
- `start_index` (dans `reset`) : `0` pour `S0`, `1` pour `S1` ;
- `blocked` (dans `step`) : déplacement bloqué par un mur ou le bord ;
- `transferred` (dans `step`) : transfert `A → B` déclenché ;
- `pas` (dans `step`) : nombre de pas consommés dans l'épisode.

Ces champs ne sont pas des entrées cachées de l'agent : la politique ne reçoit que l'état entier `s`.
