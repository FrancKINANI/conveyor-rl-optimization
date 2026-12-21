# 7. Plan de validation et de tests

## 7.1 Philosophie de validation

Valider l'environnement avant l'entraînement. Une courbe d'apprentissage ne peut pas établir que la logique de transition est correcte. Une dynamique incorrecte peut tout de même produire une politique d'apparence stable.

## 7.2 Tests de configuration

- Les dimensions de la grille sont exactement 5 × 5.
- Il existe exactement trois murs uniques.
- Les deux départs sont des cases traversables valides.
- `A`, `B` et `G` sont des cases traversables valides.
- Aucun chevauchement de coordonnées interdit n'existe.
- Les deux départs peuvent atteindre le dépôt.
- Les contraintes de longueur de trajet requises sont satisfaites selon la définition d'un pas de l'énoncé.

## 7.3 Tests unitaires de transition

Créer des tests déterministes pour :
1. un déplacement ordinaire vers une case libre ;
2. un déplacement bloqué par un mur ;
3. un déplacement au-delà de chaque bord de la grille ;
4. l'entrée sur `A` avec temporisation `0` ;
5. l'entrée sur `A` avec temporisation `1` ;
6. l'entrée sur `A` avec temporisation `2` ;
7. un déplacement ailleurs avec temporisation `0` ;
8. un déplacement ailleurs avec temporisation `1` ;
9. un déplacement ailleurs avec temporisation `2` ;
10. un transfert réussi place le robot en `B` ;
11. le transfert recharge la valeur de variante correcte ;
12. atteindre le dépôt termine l'épisode ;
13. la limite de pas tronque au lieu de signaler faussement un succès ;
14. les drapeaux de terminaison et de troncature ne sont pas tous deux positionnés, sauf si l'API autorise explicitement ce cas limite.

Les sorties attendues doivent être calculées à partir des règles finales vérifiées de l'énoncé, pas devinées.

## 7.4 Tests du Q-learning

- La table Q a les dimensions et l'initialisation attendues.
- La sélection gloutonne renvoie une action maximale.
- Les égalités sont départagées entre les actions maximales.
- L'exploration sélectionne dans l'ensemble d'actions autorisé.
- La mise à jour non terminale utilise `r + gamma * max(Q[next_state])`.
- La mise à jour réellement terminale ne bootstrappe pas.
- Le traitement de la troncature suit la convention documentée de limite de temps.
- La mise à jour ne modifie que l'entrée état-action visitée.

## 7.5 Tests de reproductibilité

Exécuter deux fois un entraînement court avec la même graine et la même configuration. Comparer :
- les journaux d'épisodes ;
- la table Q finale ;
- les résultats d'évaluation.

Puis exécuter avec une graine différente et vérifier que les flux aléatoires peuvent produire des séquences d'expérience différentes.

## 7.6 Portes d'acceptation

**Porte A — Environnement approuvé :** tous les tests de configuration et de transition passent.

**Porte B — Agent approuvé :** les mises à jour Q calculées à la main correspondent à la sortie du code.

**Porte C — Expérience approuvée :** tous les runs requis sont terminés et les journaux sont présents.

**Porte D — Rapport approuvé :** chaque conclusion est étayée par des résultats et les limites sont énoncées.
