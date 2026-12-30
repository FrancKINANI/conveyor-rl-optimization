# 8. Rapport et soutenance orale

> **Rapport court rédigé.** Le rapport final est [`rapport.md`](../rapport.md) (10 sections, résultats mesurés du 30 décembre 2026, incluant l'extension de ré-entraînement et la sensibilité au compteur initial). Les sections ci-dessous conservent la structure attendue, les questions de soutenance et le plan de démonstration ; la fiche de réponses argumentées est en §8.4 et le script rejouable est [`scripts/demo.py`](../scripts/demo.py).

## 8.1 Structure de rapport suggérée

1. **Introduction** — abstraction pratique et objectif du projet.
2. **Définition du problème** — grille, convoyeur, temporisation et contraintes.
3. **Formulation du MDP** — états, actions, transitions, récompenses et fins d'épisode.
4. **Méthode** — Q-learning, epsilon-greedy et hyperparamètres.
5. **Implémentation** — architecture, API de l'environnement et tests.
6. **Protocole expérimental** — expérience principale sur la grille initiale, expérience de robustesse sur la variante sans ré-entraînement, extension de ré-entraînement séparée et analyse de sensibilité au compteur initial ; graines, baseline et métriques.
7. **Résultats** — tableaux, graphiques et trajectoires apprises, issus des runs reproductibles de l'implémentation.
8. **Discussion** — interprétation, comportements inattendus et analyse des échecs.
9. **Limites** — gridworld déterministe simplifié, petit espace d'états atteignables, dépendance à la carte, trois graines.
10. **Conclusion et travaux futurs** — ce qui a été appris et ce qui pourrait être étendu.

## 8.2 Questions auxquelles l'étudiant doit pouvoir répondre

- Pourquoi la temporisation fait-elle partie de l'état ?
- Que se passerait-il si l'état ne contenait que la position du robot ?
- Pourquoi le transfert est-il une transition d'environnement plutôt qu'une cinquième action de l'agent ?
- Quelle est la différence entre une politique et un algorithme d'apprentissage ?
- Que représente chaque entrée de la table Q ? Pourquoi `75 × 4` alors que seuls 27 états sont atteignables depuis les départs en référence (et 9 lignes correspondent à des murs) ?
- Pourquoi ne pas masquer les actions qui visent un mur ? Quelle est la différence entre `−1` et `−4` ? Comment `+19` est-il obtenu à partir de `−1` et `+20` ?
- Pourquoi le Q-learning utilise-t-il la valeur Q maximale de l'état suivant ?
- Quelle est la différence entre exploration et exploitation ?
- Pourquoi comparer epsilon fixe et epsilon décroissant ?
- Pourquoi utiliser plusieurs graines ?
- Pourquoi évaluer avec epsilon zéro ?
- Pourquoi distinguer terminaison et troncature ?
- Comment un transfert peut-il être bénéfique dans un état et nuisible dans un autre ?
- Pourquoi la variante est-elle évaluée sans ré-entraînement ? Pourquoi `S0` reste-t-il soluble sur la variante alors que la politique figée y échoue ?
- Quelles preuves soutiennent la conclusion qu'un agent est meilleur ?
- Quelles sont les limites du modèle ?

## 8.3 Plan de démonstration

La démonstration finale est rejouable avec `python scripts/demo.py` (dépendances du projet installées) et couvre :

- la grille configurée et la légende ;
- les distances BFS (`6/7` en référence, `12/7` en variante) ;
- un épisode tracé à la main depuis `S0` ;
- un transfert avec temporisation nulle et une entrée sur `A` avec temporisation positive ;
- une mise à jour Q calculée à la main (`−0,1` sur transition non terminale, `1,9` sur transition terminale) ;
- une trajectoire gloutonne apprise sur la référence puis la même table Q figée sur la variante ;
- l'explication de l'échec sur `S0` en variante (boucle `B ↔ (4,1) → A → B`) et du détour alternatif de 12 pas trouvé par BFS ;
- la comparaison synthétique des agents et des scénarios (100 % / 13,51 en référence ; 49 % / −19,13 en variante pour les politiques apprises), en distinguant l'extension de ré-entraînement exécutée (100 % / +10,45 sur la variante) et la sensibilité au compteur initial `0/1/2`.

## 8.4 Fiche de réponses argumentées

- **Pourquoi la temporisation fait-elle partie de l'état ?** La dynamique d'un pas dépend du compteur : la même position `(4,1)` suivie de `ouest` transfère en `B` si `c = 0` et traverse vers `A` si `c > 0`. Sans `c`, deux situations différentes seraient confondues et le MDP ne serait plus markovien.
- **Que se passerait-il avec la position seule ?** L'agent ne pourrait pas distinguer le transfert de la traversée ; une politique dépendant seulement de `(x, y)` serait contrainte de choisir la même action dans les deux cas et échouerait sur `S0` en référence ou en variante.
- **Pourquoi le transfert est-il une transition d'environnement et non une action ?** L'énoncé décrit le transfert comme une conséquence automatique de l'entrée sur `A` avec `c = 0` ; ce n'est pas un choix du robot. L'agent garde les 4 actions cardinales.
- **Politique vs algorithme d'apprentissage ?** La politique est la règle de décision `s → a` (ici gloutonne sur Q) ; le Q-learning est l'algorithme hors politique qui met à jour `Q` à partir des transitions observées.
- **Que représente `Q(s, a)` ? Pourquoi `75 × 4` ?** C'est l'estimation du retour attendu en prenant `a` dans `s` puis en suivant la politique gloutonne. 75 états encodés × 4 actions = 300 entrées ; 9 lignes de murs inutilisées, 66 combinaisons traversables, 264 valeurs utiles au plus, 27 états atteignables en référence.
- **Pourquoi ne pas masquer les actions bloquées ?** L'énoncé donne 4 actions et une pénalité pour déplacement bloqué (`H9`, `H10`) ; le masquage modifierait l'espace d'actions. Un pas bloqué coûte `−4 = −1 − 3`, un pas normal `−1`, une réussite `+19 = −1 + 20`.
- **Pourquoi `max Q(s', ·)` dans la cible ?** Q-learning est hors politique : il met à jour vers la valeur de la meilleure action suivante, indépendamment de l'action effectivement explorée ensuite. En terminal, il n'y a pas d'état suivant à valoriser, donc la cible vaut `r` ; en troncature, la tâche n'est pas finie et le bootstrap est conservé.
- **Exploration vs exploitation ?** À chaque pas, ε-greedy explore avec probabilité ε (action uniforme parmi les 4) et exploite sinon l'action de Q maximale (départage uniforme des ex æquo). ε décroissant réduit l'exploration de `1,00` à `0,05` par interpolation linéaire : `ε(ep) = 1,00 + (0,05 − 1,00) × ep / 1499`, soit une baisse constante d'environ `0,000634` par épisode (`ε(750) ≈ 0,525`).
- **Pourquoi comparer ε fixe et ε décroissant ?** L'énoncé demande les deux configurations (`H14`) ; elles testent le compromis entre exploration persistante et exploitation croissante. Ici les deux convergent vers 100 % en évaluation sur la référence.
- **Pourquoi plusieurs graines ?** Pour vérifier que le résultat ne dépend pas d'une trajectoire aléatoire favorable ; 3 graines donnent un diagnostic descriptif de variabilité, pas une preuve statistique forte.
- **Pourquoi évaluer avec ε = 0 ?** Pour mesurer la politique apprise elle-même, sans bruit d'exploration, avec les mêmes départs et un flux de départage dédié.
- **Pourquoi distinguer terminaison et troncature ?** Atteindre `D` est une fin réelle de la tâche (pas de bootstrap) ; 50 pas est une coupure externe (l'état suivant garde une valeur, donc bootstrap conservé).
- **Comment un transfert peut-il être bénéfique dans un état et nuisible dans un autre ?** À `S0`, le transfert sert à armer le compteur (`2` en référence) pour traverser `A` au pas suivant ; en variante (`reset = 1`), le compteur retombe à `0` avant la seconde entrée, donc le transfert renvoie en `B` et entretient une boucle.
- **Pourquoi la variante est-elle évaluée sans ré-entraînement ? `S0` reste-t-il soluble ?** `H16` demande la robustesse d'une politique déjà apprise. Le BFS confirme un détour de 12 pas évitant `A`, mais la politique entraînée sur la référence ne l'exploite pas. L'extension distincte de ré-entraînement a été exécutée (`OQ-18` résolu) : ré-entraînée sur la variante, la politique réussit `100 %` des épisodes (`+10,45`, `9,55` pas) et apprend ce détour ; elle reste présentée séparément de la robustesse.
- **Pourquoi `−20` n'est-il jamais appliqué ?** Aucune règle d'échec n'est définie pour ce thème ; inventer une telle règle modifierait les récompenses et la sémantique de la troncature à 50 pas. La composante reste configurée pour honorer `H9` et rester extensible (`OQ-17` résolu).
- **Le compteur initial `0` change-t-il les résultats ?** Non pour la structure ni les succès principaux : pour `initial = 0`, `1` ou `2`, les distances BFS restent `6/7` en référence et `12/7` en variante, et les taux de réussite sont identiques. Seule une graine `fixe` en variante avec `initial = 1` accumule des pas bloqués pendant l'échec ; les états atteignables varient (`27/28/32` en référence, `22/24/28` en variante).
- **Quelles preuves soutiennent la supériorité ?** 100 % (300/300) contre 14 % (42/300) en référence, 49 % contre 9,3 % en variante, avec mêmes départs, mêmes graines d'évaluation et tables Q figées ; journal de 1 676 transitions validé par rejeu et pipeline rejoué à l'identique.
- **Quelles limites ?** Gridworld déterministe, 3 graines, petit espace d'états, dépendance à la carte, convergence empirique avec `α` constant, choix de conception documentés (`OQ-05`/`OQ-09`/`OQ-17`), sensibilité au compteur initial limitée à cette carte, dashboard React/FastAPI non implémenté (extension P7 future).
