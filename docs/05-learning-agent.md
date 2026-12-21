# 5. Spécification de l'agent apprenant

## 5.1 Algorithme

Utiliser le Q-learning tabulaire comme exigé par l'énoncé. La table de valeurs état-action stocke une estimation pour chaque couple état/action.

Dimensions conceptuelles proposées :
- positions valides de la grille × valeurs valides de temporisation ;
- quatre colonnes d'actions.

La forme exacte de la table dépend de l'encodage d'état choisi. Ne pas supposer que chaque combinaison mathématiquement possible position/temporisation est atteignable ou nécessite une ligne séparée.

## 5.2 Hyperparamètres

| Paramètre | Valeur | Signification |
|---|---:|---|
| alpha | 0,10 | Taux d'apprentissage |
| gamma | 0,95 | Facteur d'actualisation |
| episodes | 1 500 | Épisodes d'entraînement par run |
| epsilon fixe | 0,20 | Probabilité d'exploration fixe |
| début epsilon décroissant | 1,00 | Exploration initiale |
| fin epsilon décroissant | 0,05 | Exploration minimale |
| graines | 11, 22, 33 | Runs de reproductibilité indépendants |

Le calendrier exact de décroissance (linéaire, exponentiel ou autre) doit être tiré de l'énoncé. Si le classeur ne donne que les bornes, documenter et justifier l'interpolation choisie plutôt que de laisser entendre que la formule était prescrite.

## 5.3 Initialisation de la table Q

Initialiser les valeurs Q à zéro sauf indication contraire de l'énoncé.

Lors de l'exploitation, si plusieurs actions partagent la valeur Q maximale, en choisir une au hasard parmi celles à égalité. Cela évite qu'un ordre d'actions fixe crée un biais directionnel arbitraire.

## 5.4 Politique epsilon-greedy

Entraînement :
- l'agent à epsilon fixe utilise `epsilon = 0,20` pendant tout l'entraînement ;
- l'agent à epsilon décroissant commence à `1,00` et diminue jusqu'à `0,05` selon le calendrier documenté.

Évaluation :
- utiliser `epsilon = 0` afin que l'évaluation mesure la politique gloutonne apprise plutôt que l'exploration en cours.

## 5.5 Baseline aléatoire

La baseline aléatoire choisit parmi les actions valides sans consulter les valeurs Q. Elle doit utiliser le même environnement, les mêmes départs, la même limite d'épisode, les mêmes règles de récompense et les mêmes graines d'évaluation que les agents appris, dans la mesure du possible.

Documenter si la baseline est évaluée une fois par variante d'environnement ou séparément par départ. Ne pas comparer des agents dans des conditions de tâche différentes.

## 5.6 Responsabilités de la boucle d'entraînement

La boucle d'entraînement doit :
1. créer un environnement et une table Q neufs pour chaque graine/configuration ;
2. réinitialiser chaque épisode avec des flux aléatoires contrôlés ;
3. choisir les actions avec la politique de comportement ;
4. appeler la transition de l'environnement ;
5. mettre à jour uniquement la valeur `(state, action)` visitée ;
6. arrêter l'épisode en cas de terminaison ou de troncature ;
7. journaliser le retour, la longueur, le succès et epsilon de l'épisode ;
8. sauvegarder la table Q entraînée et les métadonnées du run.

## 5.7 Séparation des responsabilités

Garder ces composants indépendants :
- dynamique de l'environnement ;
- encodage état/action ;
- politique/sélection d'action ;
- mise à jour Q-learning ;
- orchestration de l'entraînement ;
- évaluation ;
- journalisation et visualisation.
