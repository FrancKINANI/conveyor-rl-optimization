# ADR-002 : Représenter l'état comme position + temporisation du convoyeur

- **Statut :** Accepté provisoirement ; vérifier la sémantique de la temporisation
- **Date :** 2026-12-21

## Contexte

La transition depuis la case `A` dépend de la temporisation du convoyeur. Deux positions identiques du robot avec des valeurs de temporisation différentes peuvent produire des états suivants différents après la même action.

## Décision

Représenter l'état par `(row, column, cooldown)`.

Ne pas inclure le compteur de pas de l'épisode, sauf si l'horizon restant modifie la dynamique de la tâche ou la décision optimale, plutôt que de servir uniquement de limite externe de troncature.

## Conséquences

- La représentation préserve la propriété de Markov pour la dynamique proposée.
- La table Q est plus grande qu'une table position seule, mais reste petite.
- Si l'horizon temporel fait partie de la tâche dépendante de l'état, l'état doit être augmenté du nombre de pas restants et la taille de la table recalculée.
