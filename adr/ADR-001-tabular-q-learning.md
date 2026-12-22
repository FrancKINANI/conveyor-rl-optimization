# ADR-001 : Apprendre une politique par Q-learning tabulaire

- **Statut :** Accepté (algorithme imposé par l'énoncé, pertinence technique démontrée ci-dessous)
- **Date :** 2026-12-21 (justification approfondie le 2026-12-22)
- **Sources :** `docs/sujet/subject.xlsx` (`H7`, `H8`, `H14`, `H15`, `H22`, `H25`–`H27`), `docs/03` §3.7, `docs/05` §5.1, `docs/10-justification-des-choix.md` (`D-01`)

## Contexte

Le sujet impose explicitement l'algorithme : `H14` demande « Entraînez une table Q » avec `α = 0,10`, `γ = 0,95`, 1 500 épisodes, deux calendriers d'exploration et des graines `11`, `22`, `33`, et précise qu'il faut « Adaptez la mise à jour de Q à la distinction entre terminaison et troncature ». `H15` demande ensuite de figer les tables Q et de comparer les politiques gloutonnes (`ε = 0`) à un agent aléatoire. Le choix du Q-learning tabulaire n'est donc pas un libre arbitre : c'est une **contrainte de conformité** du livrable.

Reste à vérifier que cette contrainte est aussi un **choix d'ingénierie pertinent** pour ce problème, et à expliciter ce qu'elle coûte. Le problème effectif :

- grille 5×5, trois murs, deux départs, quatre actions (`H7`) ;
- état discret `(x, y, c)` — position et compteur — encodé en entier (`H8`), soit 75 lignes de table dont 66 sur cases traversables (264 valeurs Q utiles au plus), et 27 états atteignables depuis les départs en référence (22 en variante) ;
- transitions et récompenses déterministes (`docs/03` §3.6, `docs/04` §4.5) ;
- horizon de 50 pas, réussite en 6–16 pas depuis les départs ;
- contraintes projet : Python ≥ 3,10, pas de Deep RL (`C-03`), exécution CPU en quelques minutes (`C-07`), dépendances limitées (`C-02`), reproductibilité par graines et auditabilité demandées (`H14`–`H15`, `H20`).

## Options examinées

| Option | Principe | Avantages | Limites pour ce problème | Verdict |
|---|---|---|---|---|
| **Q-learning tabulaire (hors politique)** | Mise à jour TD de `Q(s, a)` vers `r + γ max_a' Q(s', a')` | Imposé par `H14` ; table exhaustive de 264 valeurs utiles (`75 × 4 = 300` entrées) ; hors politique ; biais/variance maîtrisés ; inspectable à la main (`H22`) | Ne passe pas à l'échelle ; généralise mal hors états visités ; convergence théorique non garantie avec `α` constant | **Retenu** |
| SARSA (TD sur politique) | Mise à jour vers `r + γ Q(s', a')` avec `a'` issue de la politique de comportement | TD, simple, stable | Apprend la valeur de la politique ε-greedy, pas directement la politique gloutonne évaluée en `H15` ; convergence optimale seulement si `ε → 0` | Rejeté |
| Monte Carlo (contrôle) | Estimation par retour complet `G_t`, éventuellement avec importance sampling | Sans biais de bootstrap, concept simple | Variance élevée ; exige des épisodes complets et complique la distinction `terminated`/`truncated` exigée par `H14` ; importance sampling hors politique instable | Rejeté |
| Programmation dynamique (itération de valeur/politique) | Résolution exacte du MDP à partir du modèle | Exacte, sans échantillonnage | Ce n'est pas un algorithme d'apprentissage à table Q entraînée ; ne produit ni courbe d'apprentissage, ni exploration `ε`, ni runs par graines demandés par `H14` | Rejeté comme livrable ; utile comme oracle de validation optionnel |
| Q-learning avec approximation linéaire | `Q(s, a) = θ · φ(s, a)` | Généralise, petite mémoire | Approximation inutile pour 264 couples utiles ; introduit erreur d'approximation et risque de divergence (triade mortelle) ; viole l'esprit « table Q » de `H14` | Rejeté |
| DQN / Deep RL | Réseau de neurones + replay + cible | Gère des espaces continus ou perceptifs | Explicitement exclu (`C-03`) ; dépendances lourdes hors `C-02` ; non-déterminisme matériel et reproductibilité plus difficile ; surdimensionné pour 27 états atteignables | Rejeté |
| Gradient de politique (REINFORCE, actor-critic) | Optimise directement `π_θ` | Gère les actions continues, politiques stochastiques | Ne produit pas la table Q demandée ; variance élevée ; vérification manuelle des mises à jour (`H22`) plus difficile | Rejeté |
| Bandit à contexte | Apprend `Q(s, a)` sans transition | Simple | Ignore la dynamique du compteur et le crédit différé (deux entrées sur `A` à des pas différents) ; ne modélise pas un MDP séquentiel | Rejeté |
| Plus court chemin par BFS | Explorer le graphe d'états | Exact, instantané en déterministe | Ce n'est pas de l'apprentissage ; pas de table Q, pas de courbe, pas d'exploration | Utilisé uniquement comme **outil de validation** de la carte (`docs/04` §4.2) |

## Décision

Implémenter le **Q-learning tabulaire hors politique** sur une table `Q` de forme `(75, 4)` initialisée à zéro, avec politique de comportement ε-greedy sur les 4 actions et cible gloutonne :

```text
cible = r                              si terminated
cible = r + γ · max_a' Q(s', a')       sinon (y compris si truncated)
Q(s, a) ← Q(s, a) + α · (cible − Q(s, a))
```

Les détails d'encodage, d'hyperparamètres, de calendriers `ε` et de flux aléatoires sont dans `ADR-002`, `ADR-003`, `ADR-004` et `docs/05`.

## Justification

1. **Conformité au sujet.** `H14` impose la table Q, `H15` impose l'évaluation de la politique gloutonne et `H22` demande d'expliquer une mise à jour de Q. Tout autre algorithme obligerait à réinterpréter l'énoncé.
2. **Adéquation à la taille et à la structure du MDP.** L'espace d'états est fini, discret et petit : 22 positions non murales × 3 valeurs de compteur = **66 états utiles**, soit **66 × 4 = 264 valeurs Q utiles** au maximum. La table directe `75 × 4` en réserve 300, dont 36 entrées correspondant aux 9 lignes de murs (`12, 16, 18` × 3 compteurs) jamais mises à jour ; cette sur-réservation de 12 % est négligeable (quelques centaines d'octets) et simplifie l'indexation. Une table exhaustive représente exactement la fonction de valeur d'action sans hypothèse de généralisation. Depuis les départs, seuls 27 états (108 couples) sont réellement atteignables en référence et 22 (88 couples) en variante. Comparé à un réseau de neurones, l'écart de coût et de complexité est sans commune mesure pour 264 valeurs.
3. **Propriété de Markov respectée.** L'état `(x, y, c)` contient toute l'information nécessaire à la transition (`ADR-002`). Q-learning tabulaire est correct dès lors que l'état est markovien ; le choix de l'état et le choix de l'algorithme se justifient mutuellement.
4. **Hors politique = adéquation exacte au protocole.** Le sujet sépare l'entraînement exploratoire (`ε = 0,20` ou `1,00 → 0,05`) de l'évaluation de la politique gloutonne (`ε = 0`) sur table figée (`H15`). Q-learning apprend directement la cible gloutonne `max_a' Q(s', a')` indépendamment de la politique de comportement, ce qui évite le décalage SARSA entre politique apprise et politique évaluée.
5. **TD plutôt que Monte Carlo.** La mise à jour en ligne après chaque pas réduit la variance et exploite la structure déterministe des transitions. Surtout, le bootstrap sur l'état suivant reste défini lors d'une troncature à 50 pas, ce qui correspond exactement à la distinction `terminated` / `truncated` demandée par `H14` (`docs/03` §3.7).
6. **Absence des ingrédients de la triade mortelle.** Pas d'approximation de fonction, donc pas de risque de divergence lié à la combinaison bootstrap + hors politique + approximation. Les seules sources d'aléa sont l'exploration, le départage aléatoire et le tirage des départs.
7. **Coût et reproductibilité.** 6 runs × 1 500 épisodes × au plus 50 pas ≈ 450 000 transitions au total, avec un maximum sur 4 actions par pas : coût CPU négligeable et compatible avec `C-07`. Les mises à jour ne consomment aucun aléa supplémentaire ; les graines `11`, `22`, `33` suffisent à reproduire les runs.
8. **Auditabilité et valeur pédagogique.** Chaque `Q(s, a)` est un flottant lisible, chaque mise à jour est recalculable à la main (`H22`), la politique gloutonne se lit dans l'argmax par état et par compteur. C'est aussi ce qui rend possible la visualisation et le rejeu prévus dans le laboratoire (`docs/09`).
9. **Politique gloutonne lisible en évaluation.** Le maximum sur 4 actions est direct ; en cas d'égalité, le départage aléatoire uniforme sur un flux dédié reste strictement glouton, élimine le biais d'ordre d'un `argmax` déterministe et garde les trajectoires reproductibles (`ADR-003`, `D-19`).

## Conséquences

Positives :
- Chaque valeur est inspectable, traçable et vérifiable à la main.
- Empreinte mémoire minimale et exécution immédiate sur CPU.
- Adéquation directe au protocole expérimental et aux exigences de reproductibilité.
- Base simple pour l'extension laboratoire (même moteur, visualisation par état et par compteur).

Coûts et limites :
- **Passage à l'échelle.** Toute augmentation du nombre d'états (grille plus grande, compteurs plus longs, capteurs) fait croître la table linéairement en nombre d'états ; au-delà de quelques milliers d'états, une approximation ou une méthode par échantillonnage deviendrait nécessaire.
- **Couverture.** Les couples `(s, a)` jamais visités restent à zéro et ne sont pas corrigés par généralisation. Avec un budget de 1 500 épisodes et `ε > 0`, l'exploration doit couvrir les 27 états atteignables ; un `ε` trop faible ou un budget trop court laisserait des valeurs non estimées. Le journal et la courbe permettent de le détecter.
- **Convergence théorique non garantie avec `α` constant.** Le théorème de convergence du Q-learning tabulaire suppose que chaque couple est visité infiniment souvent et que les pas vérifient les conditions de Robbins–Monro (`Σα = ∞`, `Σα² < ∞`). Ici `α = 0,10` est constant et imposé par `H14` : la table suit donc une cible mouvante et se stabilise en pratique dans un voisinage, sans garantie asymptotique stricte. Le critère d'acceptation est empirique : stabilité des valeurs, performance mesurée et reproductibilité.
- **Biais de surestimation.** L'opérateur `max` surestime en général les valeurs en environnement stochastique. Ici transitions et récompenses sont déterministes et il n'y a pas d'approximation de fonction ; le risque est faible et ne justifie pas Double Q-learning, hors sujet.
- **Spécificité à la carte et à l'encodage.** Une politique apprise n'est valable que pour la grille, l'encodage et la temporisation utilisés ; l'évaluation de robustesse sur `reset = 1` mesure cet écart et ne réentraîne pas.
- **Pas d'inférence statistique forte.** Trois graines d'entraînement seulement : les écarts mesurés doivent être lus comme descriptifs.

## Conditions de réexamen

Le choix devrait être rouvert si l'un des éléments suivants devenait vrai :

- l'espace d'états dépasse quelques milliers de combinaisons ou devient continu (grille libre du laboratoire, capteurs) ;
- les transitions ou récompenses deviennent stochastiques avec forte variance, ou l'environnement devient partiellement observable (l'état markovien n'est plus accessible) ;
- les actions deviennent continues ou la politique doit être stochastique ;
- les observations deviennent des images ou des signaux bruts.

Dans ces cas, une approximation de fonction (Q-learning avec caractéristiques, DQN) ou une méthode de gradient de politique serait à évaluer dans un nouvel ADR, avec les mêmes critères : conformité, adéquation à l'espace d'états, variance, coût, reproductibilité, auditabilité.

## Vérification

- Tests de transition `T1`–`T9` avant tout entraînement (Porte A).
- Tests unitaires de mise à jour Q (terminal, tronqué, non terminal), de sélection gloutonne, de départage et de reproductibilité (Porte B, `docs/07` §7.4).
- Exemple de mise à jour recalculé à la main (`P3-06`, `H22`).
- Comparaison des politiques gloutonnes à la baseline aléatoire sur 100 épisodes × graines `101–200`, puis réévaluation figée sur la variante (`docs/06`).
- Contrôle de la couverture : les états atteignables et les couples visités sont vérifiables via le journal de transitions (`docs/06` §6.6).
