# ADR-003 : Utiliser une politique de comportement epsilon-greedy

- **Statut :** Accepté (bornes ε imposées par l'énoncé ; interpolation linéaire documentée, `OQ-09` résolu ; départage aléatoire des égalités retenu en entraînement et en évaluation)
- **Date :** 2026-12-21 (départage en évaluation précisé le 2026-12-22)

## Contexte

L'agent doit équilibrer l'exploration d'actions inconnues et l'exploitation des estimations Q courantes. L'évaluation doit mesurer ce qu'il a appris sans mélanger les performances avec des déplacements aléatoires (`H15`). La politique complète retenue est :

```text
a_t = tirage uniforme parmi les 4 actions        avec probabilité ε
a_t = tirage uniforme parmi argmax_a Q(s_t, a)    avec probabilité 1 − ε
```

Le second cas est une sélection gloutonne avec **départage aléatoire uniforme des ex æquo**, pas un `argmax` déterministe par ordre d'indice.

## Décision

Utiliser la sélection d'action epsilon-greedy pendant l'entraînement, sur les **quatre actions** sans exclusion ni masquage (une action vers un mur ou le bord reste sélectionnable et produit un pas bloqué : `−4`, position inchangée, compteur décrémenté, un pas consommé). Comparer :
- epsilon fixe = 0,20 ;
- epsilon décroissant de 1,00 à 0,05 (interpolation linéaire retenue et documentée, `OQ-09` résolu).

**Départage des égalités :** dans les deux cas gloutons (exploitation à l'entraînement et politique évaluée), tirer uniformément parmi **toutes** les actions maximales :
`a = rng.choice(np.flatnonzero(q == q.max()))`, avec `q = Q[s]`.

Pendant l'évaluation, fixer `ε = 0` : la politique est gloutonne avec le même départage aléatoire, et la table Q est figée. Le tirage utilise un flux d'actions dédié, séparé du générateur de l'environnement (`docs/06` §6.3).

## Conséquences

- Comportement simple à expliquer et à inspecter : exploration uniforme sur les 4 actions, exploitation uniforme sur les actions maximales.
- Les calendriers fixe et décroissant peuvent être comparés expérimentalement.
- Les bornes de `ε` sont imposées par `subject.xlsx` (`H14`) ; l'interpolation linéaire entre les bornes est retenue et documentée (`OQ-09` résolu) : `ε(ep) = 1,00 + (0,05 − 1,00) × ep / 1499`, baisse constante d'environ `0,000634` par épisode.
- L'évaluation n'est pas contaminée par des actions d'exploration délibérées (`ε = 0`).
- Le départage aléatoire élimine le biais d'ordre d'un `argmax` déterministe, aussi bien à l'entraînement qu'en évaluation ; en contrepartie, une politique gloutonne peut être stochastique lorsque plusieurs actions restent à égalité, ce qui rend le flux aléatoire dédié à l'évaluation nécessaire à la reproductibilité et au rejeu.
