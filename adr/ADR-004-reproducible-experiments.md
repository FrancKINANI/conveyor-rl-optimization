# ADR-004 : Utiliser des graines explicites et des métadonnées de run

- **Statut :** Accepté
- **Date :** 2026-12-21

## Contexte

L'exploration, le départage, la sélection du départ et les actions de la baseline aléatoire peuvent dépendre de générateurs de nombres aléatoires. Un seul run ne suffit pas à caractériser la performance.

## Décision

Utiliser les graines d'entraînement `11`, `22` et `33` pour des runs indépendants, comme spécifié dans `subject.xlsx` (`H14`), et les graines d'évaluation `101` à `200` (`H15`) pour les 100 épisodes d'évaluation par politique et par graine d'entraînement. Utiliser des objets générateurs explicites et séparés par usage (environnement, actions de l'agent, actions de la baseline aléatoire) et enregistrer la graine et la configuration de chaque run.

## Conséquences

- Un run peut être reproduit avec le même code, les mêmes versions de dépendances et le même ordre d'appels aléatoires.
- Plusieurs graines exposent la sensibilité à l'expérience stochastique.
- Rapporter les résultats par graine ainsi que la moyenne et l'écart-type agrégés.
- Une graine ne garantit pas la reproductibilité à travers des changements logiciels arbitraires ou des sources aléatoires non contrôlées.
