# 3. Formalisation du problème

## 3.1 Interaction agent-environnement

À chaque pas de décision :
1. L'agent reçoit l'état courant `s_t`.
2. Il sélectionne une action `a_t`.
3. L'environnement applique les règles de déplacement et de convoyeur.
4. L'environnement renvoie l'état suivant `s_(t+1)`, la récompense `r_(t+1)` et les drapeaux de fin d'épisode.
5. L'agent met à jour son estimation et sélectionne l'action suivante.

L'agent ne commande pas directement le convoyeur. Il sélectionne un déplacement cardinal ; l'environnement applique tout transfert automatique dans le cadre de la transition.

## 3.2 Définition du MDP

La tâche est représentée comme un processus de décision markovien (MDP) :

`M = (S, A, P, R, gamma)`

- `S` : ensemble des états valides de l'environnement.
- `A` : quatre actions de déplacement cardinal.
- `P(s' | s, a)` : modèle de transition.
- `R(s, a, s')` : règle de récompense.
- `gamma` : facteur d'actualisation.

L'environnement est censé être déterministe : pour un état et une action fixés, l'état suivant et la récompense doivent être fixes. Confirmer avec l'énoncé.

## 3.3 Représentation de l'état

État proposé :

` s = (row, column, cooldown) `

où :
- `row` et `column` identifient la case du robot ;
- `cooldown ∈ {0, 1, 2}` dans la configuration de référence.

La temporisation doit faire partie de l'état, car des positions physiques identiques avec des valeurs de temporisation différentes peuvent produire des transitions différentes. L'omettre fusionnerait des situations aux dynamiques futures différentes et violerait la représentation de Markov.

Le compteur de pas de l'épisode ne fait pas automatiquement partie de l'état. Si la limite de 50 pas n'est qu'une troncature externe de temps, elle peut rester une comptabilité d'épisode. Si le temps restant modifie l'action optimale ou fait partie des règles terminales de la tâche, augmenter l'état avec les pas restants. Cela doit être décidé à partir de la sémantique exacte de l'énoncé.

## 3.4 Espace d'actions

Utiliser des identifiants d'action stables :

| ID | Action | Delta |
|---:|---|---|
| 0 | Nord | (-1, 0) |
| 1 | Sud | (+1, 0) |
| 2 | Est | (0, +1) |
| 3 | Ouest | (0, -1) |

L'encodage final des actions doit rester cohérent entre l'environnement, la table Q, les tests, les graphiques et le rapport.

## 3.5 Sémantique de transition du convoyeur — interprétation proposée

L'interprétation de travail discutée jusqu'ici est :

- Si le robot entre sur `A` alors que la temporisation est `0`, il est immédiatement transféré vers `B` ; la temporisation est rechargée à la valeur configurée (`2` en référence ou `1` en variante).
- Si le robot effectue un pas sans transfert alors que la temporisation est positive, celle-ci diminue de un.
- Si la temporisation est déjà `0` et qu'un pas sans transfert a lieu, elle reste à `0`.
- Un transfert est automatique et ne nécessite pas une seconde action de l'agent.

Question d'ordre non résolue importante : lorsqu'un déplacement entre sur `A` avec une temporisation `1`, l'environnement teste-t-il d'abord la disponibilité (donc pas de transfert, puis la temporisation passe à `0`), ou décrémente-t-il d'abord (donc le transfert se déclenche immédiatement) ? La discussion antérieure a adopté la première interprétation, mais le classeur doit être vérifié avant l'implémentation.

## 3.6 Récompense et objectif

Le souvenir de l'étudiant est que chaque déplacement non terminal coûte `-1`. Sous cette règle, les trajets réussis plus courts accumulent un retour négatif plus faible et sont préférés, toutes choses égales par ailleurs.

La récompense exacte pour atteindre le dépôt et toute pénalité pour action bloquée doivent être transcrites depuis l'énoncé. Le retour d'un épisode est :

`G = sum_t gamma^t * r_(t+1)`

L'agent cherche à maximiser le retour espéré, pas à minimiser directement le nombre de pas. La conception de la récompense aligne ces objectifs si chaque pas supplémentaire a un coût négatif et si la récompense terminale n'introduit pas d'incitation contradictoire.

## 3.7 Q-learning

Pour une transition non terminale :

`Q(s,a) ← Q(s,a) + alpha [r + gamma max_a' Q(s',a') - Q(s,a)]`

Pour une transition réellement terminale, ne pas bootstrapper à partir d'une valeur Q d'état suivant :

`Q(s,a) ← Q(s,a) + alpha [r - Q(s,a)]`

Une troncature par limite de temps termine la boucle d'épisode courante, mais est conceptuellement différente de l'atteinte d'un état terminal. Le maintien du bootstrap lors d'une troncature doit suivre la sémantique Gymnasium choisie et les instructions de l'énoncé.

## 3.8 Politique

La politique de comportement pendant l'entraînement est epsilon-greedy :
- avec probabilité `epsilon`, sélectionner une action valide aléatoire ;
- sinon, sélectionner une action de valeur Q maximale ;
- départager aléatoirement les égalités entre toutes les actions maximales.

Pour l'évaluation, utiliser une politique gloutonne (`epsilon = 0`) avec départage aléatoire si plusieurs actions restent à égalité.
