# 8. Rapport et soutenance orale

## 8.1 Structure de rapport suggérée

1. **Introduction** — abstraction pratique et objectif du projet.
2. **Définition du problème** — grille, convoyeur, temporisation et contraintes.
3. **Formulation du MDP** — états, actions, transitions, récompenses et fins d'épisode.
4. **Méthode** — Q-learning, epsilon-greedy et hyperparamètres.
5. **Implémentation** — architecture, API de l'environnement et tests.
6. **Protocole expérimental** — variantes, graines, baseline et métriques.
7. **Résultats** — tableaux, graphiques et trajectoires apprises.
8. **Discussion** — interprétation, comportements inattendus et analyse des échecs.
9. **Limites** — gridworld déterministe simplifié, petit espace d'états, dépendance à la carte.
10. **Conclusion et travaux futurs** — ce qui a été appris et ce qui pourrait être étendu.

## 8.2 Questions auxquelles l'étudiant doit pouvoir répondre

- Pourquoi la temporisation fait-elle partie de l'état ?
- Que se passerait-il si l'état ne contenait que la position du robot ?
- Pourquoi le transfert est-il une transition d'environnement plutôt qu'une cinquième action de l'agent ?
- Quelle est la différence entre une politique et un algorithme d'apprentissage ?
- Que représente chaque entrée de la table Q ?
- Pourquoi le Q-learning utilise-t-il la valeur Q maximale de l'état suivant ?
- Quelle est la différence entre exploration et exploitation ?
- Pourquoi comparer epsilon fixe et epsilon décroissant ?
- Pourquoi utiliser plusieurs graines ?
- Pourquoi évaluer avec epsilon zéro ?
- Pourquoi distinguer terminaison et troncature ?
- Comment un transfert peut-il être bénéfique dans un état et nuisible dans un autre ?
- Quelles preuves soutiennent la conclusion qu'un agent est meilleur ?
- Quelles sont les limites du modèle ?

## 8.3 Plan de démonstration

La démonstration finale doit inclure :
- la grille configurée et la légende ;
- un épisode tracé à la main ;
- un transfert avec temporisation nulle ;
- une tentative d'entrée sur `A` alors que la temporisation est positive ;
- une mise à jour Q calculée à la main ;
- une trajectoire gloutonne apprise ;
- une comparaison synthétique des agents et des variantes de convoyeur.
