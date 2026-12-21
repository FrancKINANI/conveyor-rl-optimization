# 4. Spécification de l'environnement

## 4.1 Modèle de grille

- Dimensions : 5 lignes × 5 colonnes.
- Exactement trois cases de mur.
- Deux cases de départ autorisées.
- Une case d'entrée de convoyeur `A`.
- Une case de destination de convoyeur `B`.
- Une case de cible/dépôt `G`.

Les coordonnées ne sont volontairement pas attribuées dans ce document. Elles ne doivent être choisies qu'après vérification de toutes les contraintes de l'énoncé original et validation de l'atteignabilité.

## 4.2 Configuration

L'environnement doit recevoir un objet de configuration contenant :
- les dimensions de la grille ;
- les coordonnées des murs ;
- les coordonnées de départ autorisées ;
- les coordonnées de `A`, `B` et `G` ;
- la valeur de rechargement de la temporisation (`2` ou `1`) ;
- le nombre maximal de pas par épisode (rapporté à 50 ; à vérifier) ;
- la configuration des récompenses.

Valider à la construction :
- chaque coordonnée est dans la grille ;
- les murs sont uniques ;
- les cases spéciales ne se chevauchent pas sauf si explicitement autorisé ;
- les cases de départ sont traversables ;
- `A`, `B` et `G` sont traversables ;
- exactement trois murs sont configurés ;
- les deux départs peuvent atteindre le dépôt selon les règles de transition ;
- les contraintes de longueur de trajet de l'énoncé sont satisfaites.

## 4.3 Contrat de reset

`reset(seed)` doit :
1. initialiser le générateur aléatoire à partir de la graine fournie ;
2. sélectionner l'un des deux départs autorisés selon la règle de l'énoncé ;
3. initialiser la temporisation à sa valeur spécifiée ;
4. réinitialiser le compteur de pas de l'épisode ;
5. renvoyer l'observation initiale et les informations de diagnostic.

La valeur initiale de la temporisation et le caractère uniforme ou non de la sélection du départ sont à déterminer tant qu'ils ne sont pas vérifiés.

## 4.4 Contrat de step

`step(action)` doit :
1. valider l'identifiant d'action ;
2. calculer la case adjacente visée ;
3. appliquer le comportement de mur et de bord de l'énoncé ;
4. déterminer si le déplacement entre sur `A` ;
5. appliquer la disponibilité du convoyeur et l'ordre de la temporisation ;
6. mettre à jour la position du robot, y compris le transfert automatique s'il est déclenché ;
7. calculer la récompense ;
8. incrémenter le compteur de pas de l'épisode ;
9. positionner `terminated` pour une vraie fin/échec de tâche ;
10. positionner `truncated` lorsque la limite externe de pas est atteinte sans événement terminal ;
11. renvoyer l'observation, la récompense, `terminated`, `truncated` et les informations de diagnostic.

Le comportement exact en cas de tentative de déplacement dans un mur ou hors de la grille est à déterminer.

## 4.5 Fins d'épisode

- `terminated=True` : la tâche a atteint un véritable état terminal, comme le dépôt (et tout état d'échec explicitement spécifié).
- `truncated=True` : une limite externe d'épisode a été atteinte avant un état terminal.

Ne pas fusionner ces deux drapeaux en un concept interne unique. La cible Q-learning et la logique d'évaluation doivent les traiter délibérément.

## 4.6 Observation

L'observation doit encoder `(row, column, cooldown)` sans ambiguïté. Un tuple ou un encodage entier stable sont acceptables. Pendant le développement, préférer le tuple car il est plus facile à inspecter.

Si Gymnasium est utilisé, définir un espace d'observation et un espace d'action qui décrivent fidèlement les observations et les actions. Si l'énoncé attend un environnement personnalisé, conserver une interface simple compatible avec les conventions `reset` et `step` de Gymnasium.

## 4.7 Diagnostics

Le dictionnaire `info` doit éventuellement exposer des détails de transition interprétables pour les tests et le débogage, par exemple :
- position précédente ;
- position visée ;
- déplacement bloqué ou non ;
- transfert déclenché ou non ;
- temporisation avant et après ;
- identifiant du départ sélectionné.

Ne pas utiliser les champs de diagnostic comme entrées cachées de l'agent.
