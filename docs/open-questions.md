# Questions ouvertes et registre de vérification

Ce registre empêche des hypothèses de devenir silencieusement des exigences. Résoudre chaque point en vérifiant le classeur d'énoncé original ou en consignant une décision de conception explicite et justifiée.

| ID | Question | Statut actuel | Action requise |
|---|---|---|---|
| OQ-01 | Coordonnées exactes des trois murs, des deux départs, de `A`, `B` et du dépôt | Non spécifiées dans la documentation actuelle | Rouvrir le classeur ; si le choix est libre, concevoir et valider la carte |
| OQ-02 | Récompense exacte pour atteindre le dépôt | Inconnue | Transcrire la valeur exacte |
| OQ-03 | Chaque déplacement non terminal est-il récompensé `-1` ? | L'étudiant se souvient de `-1` | Vérifier la formulation et les exceptions |
| OQ-04 | Pénalité/récompense pour une tentative de déplacement dans un mur ou hors de la grille | Inconnue | Vérifier |
| OQ-05 | Temporisation initiale au reset de l'épisode | Inconnue | Vérifier |
| OQ-06 | Ordre exact des événements lors de l'entrée sur `A` avec temporisation `1` | Interprétation antérieure : tester la temporisation avant décrément ; pas de transfert, puis décrément à zéro | Vérifier explicitement |
| OQ-07 | Un transfert réussi compte-t-il comme un déplacement/pas ou comme un pas séparé ? | Interprétation de travail : une action/pas de l'agent ; le transfert est automatique dans la transition | Vérifier |
| OQ-08 | La temporisation se décrémente-t-elle lors d'un déplacement bloqué ? | Inconnu | Vérifier |
| OQ-09 | Formule exacte de décroissance d'epsilon | Bornes connues (1,00 à 0,05) ; calendrier inconnu | Vérifier ou documenter le calendrier choisi |
| OQ-10 | Nombre exact d'épisodes d'évaluation | Inconnu | Vérifier |
| OQ-11 | Les départs sont-ils sélectionnés aléatoirement, alternés ou évalués séparément ? | Inconnu | Vérifier |
| OQ-12 | La limite de 50 pas est-elle une limite de troncature d'épisode ? | Rapporté dans les notes antérieures du projet | Vérifier |
| OQ-13 | Signification de la contrainte de trajet de 6–16 pas | Rapportée comme exigence de longueur de trajet | Vérifier s'il s'agit du plus court chemin, du chemin choisi ou de tous les départs |
| OQ-14 | Les actions invalides sont-elles exclues ou exécutées comme déplacements bloqués avec pénalité ? | Proposition de conception : conserver les quatre actions et encoder la règle de déplacement bloqué spécifiée ; une discussion antérieure envisageait le masquage | Décider à partir de l'énoncé |
| OQ-15 | L'environnement est-il déterministe ? | Hypothèse de travail : oui | Vérifier |

## Critères de gel

Ne pas figer la spécification de l'environnement ni implémenter la logique de transition finale tant que OQ-02 à OQ-08 et OQ-12 à OQ-14 ne sont pas résolues. Les coordonnées de la carte ne peuvent être choisies qu'après compréhension de toutes les contraintes structurelles et de longueur de trajet.
