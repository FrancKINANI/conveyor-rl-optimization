# 8. Rapport et soutenance orale

## 8.1 Structure de rapport suggérée

1. **Introduction** — abstraction pratique et objectif du projet.
2. **Définition du problème** — grille, convoyeur, temporisation et contraintes.
3. **Formulation du MDP** — états, actions, transitions, récompenses et fins d'épisode.
4. **Méthode** — Q-learning, epsilon-greedy et hyperparamètres.
5. **Implémentation** — architecture, API de l'environnement et tests.
6. **Protocole expérimental** — expérience principale sur la grille initiale, expérience de robustesse sur la variante sans ré-entraînement, extension optionnelle ; graines, baseline et métriques.
7. **Résultats** — tableaux, graphiques et trajectoires apprises (résultats v1 historiques tant que la réexécution P4-08 n'a pas été faite).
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

La démonstration finale doit inclure :
- la grille configurée et la légende ;
- un épisode tracé à la main ;
- un transfert avec temporisation nulle ;
- une tentative d'entrée sur `A` alors que la temporisation est positive ;
- une mise à jour Q calculée à la main ;
- une trajectoire gloutonne apprise, sur la grille initiale puis sur la variante avec la même table Q figée ;
- l'explication de l'échec sur `S0` en variante (boucle `A → B`) et du détour alternatif de 12 pas trouvé par BFS ;
- une comparaison synthétique des agents et des scénarios (initiale vs variante), en distinguant l'extension de ré-entraînement.
