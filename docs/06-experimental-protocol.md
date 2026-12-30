# 6. Protocole expérimental

> **Sources.** Les paramètres d'entraînement, les graines, le nombre d'épisodes d'évaluation et la variante sont fixés par `docs/sujet/subject.xlsx` (`H14`, `H15`, `H16`, `F2`). La distinction entre expérience principale, expérience de robustesse et réentraînement complémentaire est explicitée ci-dessous pour lever toute ambiguïté.

## 6.1 Questions de recherche

- RQ1 : Le Q-learning surpasse-t-il une politique aléatoire dans cet environnement ?
- RQ2 : Comment ε fixe se compare-t-il à ε décroissant ?
- RQ3 : Comment le passage du rechargement de temporisation de `2` à `1` affecte-t-il une politique **déjà apprise**, réévaluée sans ré-entraînement ?
- RQ4 : La performance varie-t-elle fortement selon les graines aléatoires ?
- RQ5 : Quelles stratégies la politique gloutonne apprise utilise-t-elle autour de `A`, `B`, des murs et du dépôt ?
- RQ6 (extension) : Un ré-entraînement sur la variante permet-il à l'agent de s'adapter à la nouvelle temporisation ?

## 6.2 Les trois expériences

| Expérience | Entraînement | Évaluation | Rôle |
|---|---|---|---|
| **1. Principale** | Sur la configuration initiale (`reset = 2`) : 2 stratégies d'exploration × 3 graines × 1 500 épisodes = **6 runs**, soit 6 tables Q | 3 politiques (Q ε fixe, Q ε décroissant, aléatoire) × 3 graines d'entraînement × 100 épisodes sur `reset = 2` = **900 épisodes** | Comparaison demandée par l'énoncé entre agents et stratégies d'exploration |
| **2. Robustesse** | **Aucun** : les 6 tables Q de l'expérience 1 sont figées | Les 3 politiques (dont la baseline) réévaluées sur la variante `reset = 1` avec le même protocole : **900 épisodes** | Mesurer l'effet de la variante sur une politique déjà apprise (`H16`) ; c'est la ligne « Variante » du tableau principal |
| **3. Complémentaire — extension (hors consigne)** | Ré-entraînement sur la variante `reset = 1` : ε décroissant uniquement, 3 graines × 1 500 épisodes, dans un répertoire dédié `experiments/runs/extension_variante/` | 3 graines × 100 épisodes sur `reset = 1` = **300 épisodes** | Extension exécutée pour vérifier que la variante reste apprenable ; résultats : `100 %` de réussite, retour `+10,45`, `9,55` pas réussis ; ne remplace pas l'expérience de robustesse |
| **4. Sensibilité (complémentaire)** | Compteur initial `0`, `1`, `2` : `initial = 0` réutilise les 6 tables Q de l'expérience 1 ; `initial = 1` et `2` ré-entraînent 2 modes × 3 graines × 1 500 épisodes sur la référence | 3 politiques × 2 scénarios × 3 graines × 100 épisodes pour chaque valeur de `initial` | Vérifier que le choix `initial = 0` ne conditionne ni la solubilité ni les conclusions principales |

**Point important.** Les « deux configurations » de l'énoncé (`H14`) désignent les deux stratégies d'exploration (ε fixe et ε décroissant), **pas** les deux variantes de convoyeur. Il n'y a donc que **6 runs d'entraînement Q-learning** dans le protocole requis, tous sur la configuration initiale (`reset = 2`). La variante ne fait l'objet que d'une **réévaluation** des politiques figées (`H16`).

### Facteurs de l'expérience principale et de robustesse

| Facteur | Niveaux |
|---|---|
| Politique évaluée | Aléatoire, Q-learning ε fixe, Q-learning ε décroissant |
| Scénario d'évaluation | Initiale (`reset = 2`) ; variante (`reset = 1`) |
| Graine d'entraînement | 11, 22, 33 |
| Stratégie d'exploration entraînée | ε fixe 0,20 ; ε décroissant 1,00 → 0,05 |
| Épisodes d'entraînement | 1 500 par run |
| Épisodes d'évaluation | 100 par politique, par scénario et par graine d'entraînement |
| Graines d'évaluation | 101 à 200 |
| Taux d'apprentissage | 0,10 |
| Facteur d'actualisation | 0,95 |

## 6.3 Reproductibilité

Utiliser des générateurs explicites plutôt qu'un aléa global non contrôlé. L'implémentation sépare les flux suivants :

| Usage | Flux |
|---|---|
| Exploration et départage des égalités en entraînement | `np.random.default_rng(graine_entraînement)` (`graine ∈ {11, 22, 33}`) |
| Départage des égalités en évaluation (politiques apprises) | `np.random.default_rng(20000 + graine_entraînement)` (un générateur neuf par évaluation de politique, c'est-à-dire par couple politique/scénario/graine d'entraînement, consommé au fil des épisodes) |
| Sélection du départ dans l'environnement | `env.reset(seed=graine)` au premier épisode d'entraînement, puis même générateur `self.np_random` de l'environnement |
| Actions de la baseline aléatoire | `np.random.default_rng(10000 + graine_entraînement)`, soit `10011`, `10022`, `10033` |
| Départs en évaluation | `env.reset(seed=sd)` pour `sd = 101, 102, ..., 200` |

Conséquences :
- à graine, code, dépendances et ordre d'appels identiques, un run d'entraînement est reproductible ;
- les politiques d'évaluation voient exactement les mêmes départs pour une graine d'évaluation donnée, ce qu'un test vérifiera par assertion ;
- les actions de l'agent aléatoire ne partagent pas le flux de l'environnement ;
- le départage aléatoire des ex æquo en évaluation dispose d'un flux dédié, distinct à la fois du flux d'entraînement, du flux de l'environnement et du flux de la baseline.

Enregistrer la graine et toutes les valeurs de configuration pertinentes avec chaque run.

## 6.4 Protocole d'évaluation

Après l'entraînement, figer la table Q et évaluer sa politique gloutonne avec `epsilon = 0`. Ne pas mettre à jour Q pendant l'évaluation.

Utiliser les mêmes conditions d'évaluation pour toutes les politiques :
- même carte et même variante de convoyeur pour un scénario donné ;
- même protocole de sélection du départ : `reset(seed=sd)` pour `sd` de `101` à `200` (tirage uniforme entre les deux départs via le générateur de l'environnement) ;
- même longueur maximale d'épisode (`50` actions) ;
- même fonction de récompense additive ;
- même nombre d'épisodes : **100 épisodes par politique et par graine d'entraînement** (`H15`), avec les **graines d'évaluation 101 à 200** (`H15`) ;
- départage des égalités : tirage uniforme parmi les actions maximales dans les deux modes — entraînement avec le flux `default_rng(graine_entraînement)` ; évaluation gloutonne (`ε = 0`) avec un générateur neuf par évaluation de politique, initialisé par `default_rng(20000 + graine_entraînement)` et consommé au fil des épisodes (`OQ-16` résolu).

Pour la baseline aléatoire, le flux d'actions est propre à chaque graine d'entraînement (`10000 + graine`) et les épisodes d'évaluation réutilisent les mêmes graines `101–200`.

## 6.5 Métriques

1. **Taux de réussite** = épisodes réussis / total des épisodes d'évaluation.
2. **Retour moyen par épisode** = récompense cumulée moyenne sur tous les épisodes d'évaluation.
3. **Longueur moyenne des épisodes réussis** = nombre moyen de pas parmi les épisodes réussis uniquement (les échecs sont exclus ; `NaN` si aucune réussite).
4. Diagnostic supplémentaire recommandé : taux de troncature.
5. Diagnostic supplémentaire recommandé : variabilité entre graines (écart-type et, si utile, intervalle de confiance).

Toujours indiquer le dénominateur. Le nombre moyen de pas réussis ne doit pas inclure silencieusement les épisodes échoués.

## 6.6 Journaux

Au minimum, enregistrer par épisode :
- identifiant du run (`mode_graine`, par exemple `fixe_s11`) ;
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

Le journal de transitions CSV exigé par `H20` contient les colonnes :
`run, episode, pas, etat, action, recompense, etat_suivant, termine, tronque`.

Le journal contiendra les transitions des **5 premiers et 5 derniers épisodes d'entraînement** de chaque run (extrait) et fera l'objet des contrôles suivants : plages d'états et d'actions, champs manquants, unicité de `(run, episode, pas)`, continuité `etat_suivant(t) = etat(t+1)`, rejeu de la règle de transition avec `reset = 2`, et exactement un indicateur final par épisode. Sauvegarder aussi la configuration à côté du journal.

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

Ne pas confondre les résultats de l'expérience de robustesse (politique figée réévaluée sur la variante) avec ceux de l'expérience complémentaire (ré-entraînement sur la variante). Ne pas affirmer que la temporisation `1` est universellement meilleure que la temporisation `2` : son effet dépend de la géométrie et de la façon dont le transfert interagit avec le trajet.

## 6.9 Résultats produits

Le pipeline `experiments/run_experiments.py` exécute les expériences 1, 2 et 3 ainsi que l'analyse de sensibilité 4 (`OQ-18` et `OQ-05` résolus). Les résultats mesurés et leur interprétation figurent dans `rapport.md` §7–§8 ; les artefacts sont :

- `experiments/runs/*_q.npy` et `*_episodes.csv` : 6 tables Q et 1 500 lignes par run ;
- `experiments/runs/extension_variante/` : 3 tables Q et 3 CSV d'épisodes du ré-entraînement sur la variante ;
- `results/tables/evaluation_metrics.csv`, `evaluation_episodes.csv` (1 800 épisodes), `evaluation_summary.csv`, `synthese_evaluation.md` ;
- `results/tables/extension_variante_metrics.csv`, `extension_variante_summary.csv`, `extension_variante.md` ;
- `results/tables/sensibilite_compteur_initial.csv`, `sensibilite_compteur_initial_bfs.csv`, `sensibilite_compteur_initial.md` ;
- `results/tables/analyse_variante.md` et `trajectoire_echec_variante.md` ;
- `results/logs/journal_transitions.csv` (1 676 transitions), `journal_validation.json`, `config_grille.json`, `run_metadata.json` ;
- `results/figures/courbe_apprentissage.png` et `comparaison_evaluation.png`.
