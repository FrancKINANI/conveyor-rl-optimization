# ADR-002 : Représenter l'état comme position + temporisation du convoyeur

- **Statut :** Accepté (encodage direct `75 × 4` retenu ; valeur initiale du compteur `0` documentée, sensibilité `0/1/2` mesurée, `OQ-05` résolu)
- **Date :** 2026-12-21

## Contexte

La transition depuis la case `A` dépend de la temporisation du convoyeur. Deux positions identiques du robot avec des valeurs de temporisation différentes peuvent produire des états suivants différents après la même action.

## Décision

Représenter l'état par `(x, y, c)` avec `x` ligne (ligne `row`), `y` colonne (colonne `col`), origine en haut à gauche, et `c = compteur ∈ {0, 1, 2}`, encodé en entier par `etat = position × 3 + compteur` (`position = x × 5 + y`).

Conserver la table Q **directe `75 × 4`** : 25 positions × 3 compteurs. Les 9 lignes des trois murs (`positions 12, 16, 18` × 3 compteurs) ne sont jamais atteintes ; 66 combinaisons portent sur des cases traversables, dont 27 seulement sont atteignables depuis les départs en référence (22 en variante). La table compacte `66 × 4` est une alternative écartée pour la première implémentation, qui privilégie la stabilité de l'identifiant de position et la simplicité d'encodage/débogage.

Les quatre actions restent toujours disponibles : les déplacements vers un mur ou hors grille sont exécutés comme pas bloqués (`−4`, position inchangée, compteur décrémenté, un pas consommé) et ne sont pas masqués.

Ne pas inclure le compteur de pas de l'épisode, sauf si l'horizon restant modifie la dynamique de la tâche ou la décision optimale, plutôt que de servir uniquement de limite externe de troncature.

## Conséquences

- La représentation préserve la propriété de Markov pour la dynamique proposée.
- La table Q est plus grande qu'une table position seule, mais reste petite ; la plupart des lignes sont inutilisées dans un épisode donné.
- Si l'horizon temporel fait partie de la tâche dépendante de l'état, l'état doit être augmenté du nombre de pas restants et la taille de la table recalculée.
