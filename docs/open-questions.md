# Questions ouvertes et registre de vérification

Ce registre empêche des hypothèses de devenir silencieusement des exigences. Chaque règle résolue cite sa **source** (`docs/sujet/subject.xlsx`, feuille `Sheet1`, ou décision de conception) et sa **preuve** (calcul de référence ou test prévu). Les points non explicités par le classeur restent identifiés comme choix de conception ou questions à confirmer.

| ID | Question | Statut | Source | Preuve / décision |
|---|---|---|---|---|
| OQ-01 | Coordonnées exactes des trois murs, des deux départs, de `A`, `B` et du dépôt | **Résolu — choix de conception** | `H7` : grille 5×5, 3 murs, 2 départs, réussite en 6–16 pas ; coordonnées laissées au concepteur | Carte de référence : murs `(2,2),(1,3),(3,3)`, `A=(0,4)`, `B=(2,4)`, `D=(0,3)`, départs `(2,3),(4,0)` ; méthodologie et BFS dans `docs/04` §4.2 ; tests de configuration prévus ; BFS 6/7 pas en référence et 12/7 en variante |
| OQ-02 | Récompense exacte pour atteindre le dépôt | **Résolu** | `H9` : « +20 supplémentaires en cas de réussite » (convention additive) | Configuration `recompenses.reussite = 20` ; formule `R_STEP + (R_SUCCESS if reached else 0)` ; valeur effective `+19` ; tests T6 et T9 (`r == -1 + R_SUCCESS`) |
| OQ-03 | Chaque déplacement non terminal est-il récompensé `−1` ? | **Résolu** | `H9` : « −1 par action » | Formule prévue `reward = R_STEP + ...` dans `step` ; test T6 : récompense cumulée `−len(path) + 20` ; rejeu du journal |
| OQ-04 | Pénalité pour une tentative de déplacement dans un mur ou hors de la grille | **Résolu** | `H9` : « −3 supplémentaires pour un déplacement bloqué » ; `H10` : position conservée, pas consommé | `blocked=True`, position inchangée, `r = −4` ; test T7 (mur et bord), T8 (50 actions bloquées) ; table de vérité `docs/04` §4.5 |
| OQ-05 | Temporisation initiale au reset de l'épisode | **Choix de conception — à confirmer** | `C2` : plage `0..2` ; `E2` : test manuel avec compteur `0` ; valeur initiale non écrite explicitement | `config.compteur.initial = 0` ; `reset` encode `(départ, 0)` ; à confirmer avec l'enseignant |
| OQ-06 | Ordre exact des événements lors de l'entrée sur `A` avec temporisation `1` | **Résolu** | `D2` : transfert si compteur `0`, puis décrément à chaque pas sans transfert ; `E2` : une entrée avec compteur `1` ne transfère pas | Test T2 : `(1,4), c=1` → `(A=(0,4), c=0)` sans transfert ; T3 : `c=2` → `(A=(0,4), c=1)` ; règle dans `transition` |
| OQ-07 | Un transfert réussi compte-t-il comme un déplacement/pas ou comme un pas séparé ? | **Résolu** | `D2` et `E2` : entrer par `A` produit une arrivée en `B` et un compteur à `2` | Test T1 : un seul `step` depuis `(1,4), c=0` donne `(B=(2,4), c=2)`, `transferred=True`, `r=-1` ; T5 pour la variante `(B,1)` |
| OQ-08 | La temporisation se décrémente-t-elle lors d'un déplacement bloqué ? | **Résolu — lecture littérale** | `D2` : « décrémenter le compteur lors de chaque pas sans transfert » ; `H10` : une action bloquée consomme un pas | `transition` : branche `blocked` → `max(0, cnt-1)` ; table de vérité `docs/04` §4.5 ; test unitaire dédié avec `c>0` à ajouter (`P2-04`) |
| OQ-09 | Formule exacte de décroissance d'ε | **Bornes confirmées — interpolation à confirmer** | `H14` : `1,00` au premier épisode, `0,05` au dernier ; formule non précisée | Choix de conception : interpolation linéaire `eps_debut + (eps_fin - eps_debut) * ep / (n_episodes - 1)` ; `eps(0)=1,00`, `eps(1499)=0,05` ; à confirmer avec l'enseignant |
| OQ-10 | Nombre exact d'épisodes d'évaluation | **Résolu** | `H15` : « 100 épisodes par politique et par graine d'entraînement » ; graines `101` à `200` | `config.evaluation.graines = range(101, 201)` (100 valeurs) ; boucle `run_policy` sur `EVAL_SEEDS` ; 100 lignes par politique/scénario/graine dans `EVAL` |
| OQ-11 | Les départs sont-ils sélectionnés aléatoirement, alternés ou évalués séparément ? | **Choix de conception** | `H7` : deux départs possibles ; `H15` : mêmes départs pour toutes les politiques ; méthode de tirage non imposée | `reset` : tirage uniforme avec `self.np_random.integers(2)`, `options={"start_index": i}` pour forcer ; `EVAL` vérifie `starts_by_policy` identiques |
| OQ-12 | La limite de 50 pas est-elle une limite de troncature d'épisode ? | **Résolu** | `H10` : « la limite externe de 50 actions produit une troncature si l'épisode est encore en cours » | `config.episode.max_pas = 50` ; `truncated = (not terminated) and steps >= 50` ; T8 (troncature au 50ᵉ pas), T9 (réussite au 50ᵉ pas → `terminated=True, truncated=False`) |
| OQ-13 | Signification de la contrainte de trajet de 6–16 pas | **Résolu — interprétation** | `H7` : « Choisissez deux départs permettant chacun une réussite en 6 à 16 pas » | Interprété comme plus court chemin sous les règles ; BFS : `S0` 6 (réf.) / 12 (variante), `S1` 7 / 7 ; test `6 <= d_init <= 16 and 6 <= d_var <= 16` |
| OQ-14 | Les actions invalides sont-elles exclues ou exécutées comme déplacements bloqués avec pénalité ? | **Résolu** | `H7` : quatre actions ; `H9` : pénalité pour déplacement bloqué ; `H10` : action bloquée garde la position et consomme un pas | Pas de masquage : `rng.integers(4)` et `rng.choice(np.flatnonzero(q == q.max()))` sur les 4 colonnes ; branche `blocked` dans `transition` ; T7 ; aucune action exclue |
| OQ-15 | L'environnement est-il déterministe ? | **Résolu — choix de conception** | `D2`/`E2` décrivent une règle déterministe sans stochasticité ; `C2` fixe les états discrets | `transition` est une fonction pure sans tirage aléatoire ; T1–T9 rejouent des sorties uniques ; le hasard porte uniquement sur le départ (`reset`) et l'exploration |
| OQ-16 | Départage des égalités en évaluation gloutonne | **Résolu — choix de conception** | Choix de conception ; `H15` exige ε=0 et des flux d'actions séparés, sans préciser le départage | Tirage uniforme parmi toutes les actions maximales dans les deux modes : `rng.choice(np.flatnonzero(q == q.max()))` ; flux dédié `default_rng(20000 + graine_entraînement)` en évaluation (séparé de l'environnement), test de distribution et de reproductibilité prévus |
| OQ-17 | Condition d'échec déclenchant la composante `−20` | **À confirmer avec l'enseignant** | `H9` : « −20 supplémentaires si la règle du sujet provoque un échec » ; aucune règle d'échec n'est décrite pour ce sujet (`B2`, `C2`, `D2`, `E2`, `F2`) | `config.recompenses.echec = -20` présent mais jamais utilisé ; aucune transition ne produit d'échec ; à confirmer |
| OQ-18 | Faut-il conserver l'expérience complémentaire de ré-entraînement sur la variante ? | **Choix de présentation à confirmer** | `H16` demande seulement de réévaluer les politiques figées sur la variante | Expérience complémentaire prévue : ré-entraînement ε-décroissant sur `reset = 1` (3 graines), séparé de l'expérience de robustesse ; décider si on le présente comme extension dans le rapport |

## Questions ouvertes — laboratoire RL interactif (extension future)

Ces points concernent le laboratoire décrit dans `docs/09-laboratoire-rl.md` (`adr/ADR-006`, `adr/ADR-007`) et ne bloquent pas le rendu du projet principal.

| ID | Question | Statut | Source | Preuve / décision |
|---|---|---|---|---|
| OQ-19 | Grille fixe 5×5 ou dimensions configurables dans le laboratoire ? | **À trancher avant P7** | `docs/09-laboratoire-rl.md` §9.2.1 | Proposition : dimensions configurables avec bornes serveur ; préréglage « sujet » 5×5 conservé |
| OQ-20 | Solution de persistance des runs (SQLite + artéfacts JSON/NPZ proposée) | **À trancher avant P7** | `adr/ADR-007` | Proposition : métadonnées SQLite, artéfacts par run ; schéma à figer en L0/L3 |
| OQ-21 | Progression temps réel : polling ou SSE ? | **À trancher avant P7** | `docs/09-laboratoire-rl.md` §9.4 ; `adr/ADR-006` | Polling simple par défaut ; SSE si nécessaire |
| OQ-22 | Déploiement local uniquement ou accès multi-utilisateur ? | **À trancher avant P7** | `docs/09-laboratoire-rl.md` §9.6 | Proposition : local uniquement par défaut ; toute exposition réseau nécessite une décision supplémentaire |
| OQ-23 | Mode « sujet strict » (contraintes 6–16 pas, récompenses imposées) vs mode libre | **À trancher avant P7** | `docs/09-laboratoire-rl.md` §9.9 | Proposition : préréglage sujet par défaut + mode libre explicitement signalé |

## Points restant à confirmer avec l'enseignant

- `OQ-05` : valeur initiale du compteur fixée à `0` comme choix de conception.
- `OQ-09` : interpolation linéaire d'ε entre `1,00` et `0,05` (bornes confirmées).
- `OQ-17` : existence éventuelle d'une condition d'échec à `−20` pour ce sujet.
- `OQ-18` : maintien de l'extension de ré-entraînement dans le rapport.

Questions ouvertes du laboratoire futur (`OQ-19` à `OQ-23`) : dimensions configurables, persistance, progression temps réel, déploiement, mode sujet strict ou libre.

`OQ-16` est tranché : départage aléatoire uniforme des égalités en entraînement et en évaluation, ce dernier avec un flux d'actions dédié.

Les règles de transition, de récompense, de fin d'épisode, de taille de table et de protocole principal sont, elles, résolues et tracées ci-dessus.
