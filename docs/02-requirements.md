# 2. Spécification des exigences

> **Note.** Ce document est la baseline de travail détaillée. Le cahier des charges présenté à l'enseignant (`docs/cahier-des-charges.md`) reprend les valeurs confirmées du classeur ; les points encore ouverts restent suivis dans `docs/open-questions.md`.

## 2.1 Étiquettes des exigences

- **ÉNONCÉ** : exigence rapportée depuis l'énoncé du professeur et à vérifier dans le classeur d'origine.
- **CONVENU** : choix de conception discuté et accepté lors de la préparation du projet.
- **À DÉTERMINER** : doit être résolu à partir de l'énoncé d'origine ou par une décision de conception explicite et documentée.

## 2.2 Exigences fonctionnelles

| ID | Exigence | Source / statut |
|---|---|---|
| FR-01 | Représenter une grille 5 × 5. | ÉNONCÉ |
| FR-02 | Placer exactement trois cases de mur. | ÉNONCÉ ; coordonnées à déterminer |
| FR-03 | Prendre en charge deux cases de départ possibles. | ÉNONCÉ ; coordonnées à déterminer |
| FR-04 | Représenter la case d'entrée du convoyeur `A`, la destination de transfert `B` et la cible/dépôt `G`. | ÉNONCÉ ; coordonnées à déterminer |
| FR-05 | Exposer quatre actions cardinales : nord, sud, est, ouest. | ÉNONCÉ |
| FR-06 | Suivre la temporisation du convoyeur comme partie de l'état de l'environnement. | CONVENU / requis par la dynamique du problème |
| FR-07 | Déclencher un transfert automatique de `A` vers `B` uniquement lorsque la temporisation est nulle, sous réserve de confirmation de l'ordre des événements. | Interprétation CONVENUE ; à vérifier |
| FR-08 | Décrémenter une temporisation positive après un pas qui ne provoque pas de transfert. | Règle de l'énoncé rapportée ; vérifier l'ordre exact |
| FR-09 | Recharger la temporisation à `2` après un transfert dans l'environnement de référence. | ÉNONCÉ |
| FR-10 | Prendre en charge une variante qui recharge la temporisation à `1`. | ÉNONCÉ |
| FR-11 | Implémenter les interfaces de reset et de transition d'un pas de l'environnement. | Exigence d'ingénierie |
| FR-12 | Implémenter le Q-learning tabulaire. | ÉNONCÉ |
| FR-13 | Comparer epsilon fixe `0,20` et epsilon décroissant de `1,00` à `0,05`. | ÉNONCÉ |
| FR-14 | Comparer à une baseline à actions aléatoires. | ÉNONCÉ |
| FR-15 | Prendre en charge 1 500 épisodes d'entraînement par run. | ÉNONCÉ |
| FR-16 | Prendre en charge les graines `11`, `22` et `33`. | ÉNONCÉ |
| FR-17 | Évaluer le taux de réussite, la récompense cumulée moyenne et le nombre moyen de pas parmi les épisodes réussis. | ÉNONCÉ |
| FR-18 | Imposer une limite d'épisode de 50 pas comme troncature, si confirmé par le classeur. | Mémoire de l'énoncé ; à vérifier |
| FR-19 | Exporter les données par épisode au format CSV et produire une courbe d'apprentissage. | Livrable de l'énoncé |
| FR-20 | Démontrer au moins une trajectoire et une mise à jour de valeur Q. | Livrable de l'énoncé |

## 2.3 Exigences de récompense

L'étudiant se souvient qu'un déplacement non terminal reçoit `-1`. Cela est cohérent avec l'objectif annoncé de préférer les trajets réussis plus courts.

La récompense exacte pour atteindre le dépôt, toute pénalité de mur/bord et l'existence éventuelle de récompenses supplémentaires pour les transitions spéciales sont **à déterminer** et doivent être lues dans le classeur. Ne pas inventer silencieusement ces valeurs.

L'implémentation doit centraliser les valeurs de récompense dans un objet de configuration unique plutôt que de disperser des littéraux numériques dans le code.

## 2.4 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| NFR-01 | Transitions d'environnement déterministes pour un état et une action fixés, sauf si l'énoncé spécifie explicitement une stochasticité. |
| NFR-02 | Génération de nombres aléatoires reproductible à l'aide de graines explicites par run. |
| NFR-03 | La logique de l'environnement doit être indépendante de la logique de Q-learning. |
| NFR-04 | Les règles de transition doivent être testées unitairement avant l'entraînement. |
| NFR-05 | L'entraînement et l'évaluation doivent être des procédures séparées. |
| NFR-06 | L'évaluation d'une politique apprise doit utiliser une sélection d'action gloutonne (`epsilon = 0`) sauf si l'énoncé spécifie autre chose. |
| NFR-07 | Chaque expérience doit enregistrer la configuration, la graine et les métriques. |
| NFR-08 | Le code et la documentation doivent distinguer la terminaison (succès/échec) de la troncature par limite de temps. |
| NFR-09 | Les coordonnées de la grille et les règles doivent être configurables plutôt que codées en dur dans plusieurs modules. |
| NFR-10 | Les conclusions doivent être étayées par des résultats mesurés. |

## 2.5 Liste de contrôle des livrables

- [ ] Implémentation Python ou notebook exécutable.
- [ ] Configuration explicite de la grille.
- [ ] Implémentation et tests de l'environnement.
- [ ] Implémentation du Q-learning.
- [ ] Agents à epsilon fixe et à epsilon décroissant.
- [ ] Baseline aléatoire.
- [ ] Exemple de CSV / journaux d'expériences.
- [ ] Courbe d'apprentissage.
- [ ] Résultats comparatifs pour les deux variantes de convoyeur.
- [ ] Analyse écrite.
- [ ] Exemple de trajectoire.
- [ ] Mise à jour Q calculée à la main.
- [ ] Explication orale des décisions de conception et des limites.
