# 1. Charte de projet

## 1.1 Contexte

Le projet modélise un robot se déplaçant dans un gridworld borné. Le robot doit atteindre un dépôt. Une case spéciale `A` peut déclencher un transfert automatique vers la case `B`, mais uniquement lorsque le compteur de temporisation du convoyeur indique que le mécanisme de transfert est disponible.

Ce petit environnement est utile pour étudier la prise de décision séquentielle sous des transitions dépendantes de l'état. Un transfert peut raccourcir un trajet dans une situation et le dégrader dans une autre. L'agent doit apprendre une politique qui tient compte à la fois de sa position et de l'état du convoyeur.

## 1.2 Énoncé du problème

Concevoir, implémenter, tester et évaluer un agent de Q-learning tabulaire qui navigue dans une grille 5 × 5 contenant des obstacles, deux positions de départ possibles, un dépôt et un mécanisme de transfert par convoyeur à temporisation.

Le projet comporte deux variantes de convoyeur :
- Référence : après un transfert réussi, régler le compteur de temporisation à `2`.
- Variante : après un transfert réussi, régler le compteur de temporisation à `1`.

Le protocole distingue trois temps : (1) l'**expérience principale** entraîne les deux stratégies d'exploration (`ε` fixe et `ε` décroissant) sur la configuration initiale (`reset = 2`) et les compare à une politique aléatoire ; (2) l'**expérience de robustesse** réévalue les tables Q figées et la baseline sur la variante (`reset = 1`), sans ré-entraînement ; (3) un **ré-entraînement sur la variante** constitue une extension complémentaire optionnelle, distincte du protocole requis.

## 1.3 Pourquoi ce problème a de la valeur

La valeur pédagogique ne réside pas seulement dans la recherche d'un chemin. Elle consiste à apprendre une politique dans un environnement où :
- une même position physique peut correspondre à des situations de décision différentes ;
- une action peut déclencher une transition d'état automatique ;
- une ressource possède un état de disponibilité / temporisation ;
- des actions localement attractives peuvent avoir de mauvaises conséquences à long terme ;
- la qualité d'une politique doit être mesurée par des expériences répétées et contrôlées.

Il s'agit d'un modèle volontairement simplifié de routage autour d'une ressource à disponibilité limitée. Ce n'est pas un système de contrôle industriel validé et il ne doit pas être présenté comme tel.

## 1.4 Objectifs

- Traduire l'énoncé en un MDP explicite.
- Implémenter l'environnement indépendamment de l'algorithme d'apprentissage.
- Vérifier les règles de transition par des tests unitaires déterministes.
- Implémenter le Q-learning tabulaire et la sélection d'action epsilon-greedy.
- Comparer l'entraînement à epsilon fixe et à epsilon décroissant sur la configuration initiale.
- Réévaluer les politiques figées sur la variante de temporisation (robustesse), sans ré-entraînement.
- Évaluer face à une baseline aléatoire à l'aide de métriques communes.
- Documenter explicitement la convention additive des récompenses et le traitement des actions bloquées.
- Expliquer la politique apprise, ses limites et les preuves expérimentales.

## 1.5 Périmètre

### Dans le périmètre
- Grille discrète 5 × 5.
- Exactement trois murs (`subject.xlsx`, `H7`).
- Deux cases de départ possibles.
- Cases spéciales `A`, `B` et dépôt `D`.
- Quatre actions cardinales, toujours sélectionnables (les actions bloquées sont exécutées avec pénalité, pas masquées).
- État de temporisation du convoyeur (`0..2`), table Q directe `75 × 4`.
- Table de Q-learning.
- Calendriers epsilon fixe et décroissant.
- Baseline aléatoire.
- Runs reproductibles avec les graines demandées.
- Métriques, journaux CSV, graphiques et analyse écrite.

### Hors périmètre, sauf si l'énoncé l'exige explicitement
- Robot ou convoyeur physique.
- Contrôle temps réel ou certification de sûreté.
- Deep Q-Networks ou politiques neuronales.
- Coordination multi-robots.
- Pannes stochastiques du convoyeur.
- Généralisation à des agencements d'entrepôt arbitraires.
- Revendications de maturité industrielle.
- Laboratoire RL interactif (interface React + backend FastAPI) : cadré et accepté pour P7 dans `docs/09-laboratoire-rl.md` et `adr/ADR-006`/`ADR-007`, non requis par l'énoncé et non développé pour ce rendu.

## 1.6 Critères de réussite

Le projet est réussi lorsque :
1. Chaque exigence de l'énoncé possède une implémentation traçable ou une raison documentée d'exclusion.
2. Les tests de transition de l'environnement passent, y compris les cas limites autour de `A`, des valeurs de temporisation et des murs.
3. Le Q-learning tourne pour le nombre d'épisodes et les hyperparamètres demandés.
4. Les runs sont reproductibles avec la même graine et le même environnement logiciel.
5. La baseline aléatoire et les politiques apprises sont évaluées selon le même protocole.
6. Les résultats incluent les valeurs par graine et les statistiques agrégées.
7. Le rapport explique à la fois les comportements réussis et les cas d'échec sans surestimer les conclusions.
