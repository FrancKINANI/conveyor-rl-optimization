# 6. Protocole expérimental

## 6.1 Questions de recherche

- RQ1 : Le Q-learning surpasse-t-il une politique aléatoire dans cet environnement ?
- RQ2 : Comment epsilon fixe se compare-t-il à epsilon décroissant ?
- RQ3 : Comment le passage du rechargement de temporisation de 2 à 1 affecte-t-il la navigation et la performance ?
- RQ4 : La performance varie-t-elle fortement selon les graines aléatoires ?
- RQ5 : Quelles stratégies la politique gloutonne apprise utilise-t-elle autour de `A`, `B`, des murs et du dépôt ?

## 6.2 Facteurs expérimentaux

| Facteur | Niveaux |
|---|---|
| Agent | Aléatoire, Q-learning epsilon fixe, Q-learning epsilon décroissant |
| Variante de convoyeur | Rechargement à 2 ; rechargement à 1 |
| Graine d'entraînement | 11, 22, 33 |
| Épisodes d'entraînement | 1 500 |
| Taux d'apprentissage | 0,10 |
| Facteur d'actualisation | 0,95 |

Cela donne six runs d'entraînement Q-learning par variante de convoyeur si les deux stratégies d'exploration sont entraînées sous les trois graines : 2 stratégies × 3 graines × 2 variantes = 12 politiques entraînées. Les runs de baseline aléatoire sont séparés et doivent être répétés suffisamment pour estimer leur variabilité.

## 6.3 Reproductibilité

Utiliser des générateurs de nombres aléatoires explicites plutôt qu'un aléa global non contrôlé. Séparer les flux aléatoires lorsque c'est pertinent pour :
- l'exploration de la politique et le départage ;
- la sélection du départ par l'environnement ;
- les actions de la baseline aléatoire ;
- les épisodes d'évaluation.

Enregistrer la graine et toutes les valeurs de configuration pertinentes avec chaque run. Une même graine, avec le même code, les mêmes dépendances et le même ordre d'appels, doit reproduire le même run.

## 6.4 Protocole d'évaluation

Après l'entraînement, figer la table Q et évaluer sa politique gloutonne avec epsilon zéro. Ne pas mettre à jour Q pendant l'évaluation.

Utiliser les mêmes conditions d'évaluation pour tous les agents :
- même carte d'environnement ;
- même variante de convoyeur ;
- même protocole de sélection du départ ;
- même longueur maximale d'épisode ;
- même fonction de récompense.

Le nombre d'épisodes d'évaluation doit être copié depuis l'énoncé ou explicitement choisi et justifié. Il est actuellement à déterminer.

## 6.5 Métriques

1. **Taux de réussite** = épisodes réussis / total des épisodes d'évaluation.
2. **Retour moyen par épisode** = récompense cumulée moyenne sur tous les épisodes d'évaluation.
3. **Longueur moyenne des épisodes réussis** = nombre moyen de pas parmi les épisodes réussis uniquement.
4. Diagnostic supplémentaire recommandé : taux d'échec/troncature.
5. Diagnostic supplémentaire recommandé : variabilité entre graines (écart-type et, si utile, intervalle de confiance).

Toujours indiquer le dénominateur. Le nombre moyen de pas réussis ne doit pas inclure silencieusement les épisodes échoués.

## 6.6 Journaux

Au minimum, enregistrer par épisode :
- identifiant du run ;
- algorithme ;
- variante de convoyeur ;
- graine d'entraînement ;
- indice d'épisode ;
- epsilon ;
- récompense cumulée ;
- longueur de l'épisode ;
- drapeau de succès ;
- drapeau `terminated` ;
- drapeau `truncated`.

Sauvegarder un CSV lisible par machine et conserver la configuration à côté.

## 6.7 Graphiques

Le pipeline complet (configuration → entraînement → politiques → évaluation → artefacts) est représenté dans [`diagrammes/dataflow-pipeline-experimental.svg`](diagrammes/dataflow-pipeline-experimental.svg).

Figures recommandées :
- retour d'entraînement en fonction de l'épisode, avec une moyenne mobile ;
- taux de réussite par fenêtres d'entraînement si pertinent ;
- comparaison des métriques d'évaluation par agent et par variante de convoyeur ;
- points par graine à côté de la moyenne agrégée ;
- une ou plusieurs trajectoires apprises annotées.

Éviter de tirer des conclusions fortes d'une seule graine ou d'une courbe lissée seule.

## 6.8 Discipline d'analyse

Pour chaque question de recherche :
1. énoncer l'hypothèse avant d'examiner les résultats ;
2. montrer la métrique ou la figure pertinente ;
3. comparer le résultat observé à l'hypothèse ;
4. discuter les mécanismes plausibles ;
5. mentionner l'incertitude et les limites.

Ne pas affirmer que la temporisation `1` est universellement meilleure que la temporisation `2` : son effet dépend de la géométrie et de la façon dont le transfert interagit avec le trajet.
