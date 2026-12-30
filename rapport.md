# Rapport — Conveyor RL Optimization

**Apprentissage par renforcement pour le routage sur un convoyeur à transfert différé**

*Rapport court du projet `conveyor-rl-optimization` — 30 décembre 2026*

> Toutes les valeurs chiffrées de ce rapport proviennent des runs reproductibles exécutés par `experiments/run_experiments.py` et consignés dans `results/` et `experiments/runs/`. Le pipeline complet (protocole principal, robustesse, extension de ré-entraînement et sensibilité au compteur initial) a été rejoué dans un répertoire temporaire avec des artefacts identiques, et le notebook `notebooks/projet_convoyeur_rl.ipynb` a été exécuté de bout en bout.

---

## 1. Introduction

Le projet étudie un **gridworld 5×5** dans lequel un robot doit atteindre un dépôt `D` en exploitant une règle originale : un **convoyeur à transfert différé** entre une entrée `A` et une sortie `B`, gouverné par un compteur de temporisation. La difficulté centrale n'est pas la taille de l'environnement — 27 états seulement sont atteignables en référence — mais le fait que la **position seule ne suffit pas à décider** : entrer sur `A` avec un compteur nul téléporte vers `B`, alors qu'entrer sur `A` avec un compteur positif permet de traverser.

L'objectif est de modéliser ce problème comme un processus de décision markovien (MDP), d'implémenter un environnement Gymnasium et un agent de **Q-learning tabulaire**, puis de comparer deux stratégies d'exploration (ε fixe et ε décroissant) à une baseline aléatoire, sur la configuration de référence et sur une variante où le compteur est rechargé à `1` au lieu de `2`. La variante est évaluée **sans ré-entraînement**, pour mesurer la robustesse de politiques déjà apprises.

---

## 2. Définition du problème

### 2.1 Grille et contraintes de l'énoncé

La carte de référence respecte les contraintes du classeur `docs/sujet/subject.xlsx` (`H7`, `H9`, `H10`, `H14`–`H16`) : grille 5×5, exactement trois murs, deux départs, quatre actions cardinales, limite de 50 pas, récompenses additives. Les coordonnées précises sont un choix de conception documenté (`OQ-01`, `docs/04` §4.2) validé par BFS.

```text
        y0   y1   y2   y3   y4
x0       .    .    .    .   S1
x1       .    .    .    .    .
x2       .    .    #    .    .
x3       D    #   S0    #    .
x4       A    .    B    .    .
```

Convention : `(x, y)` avec `x` la ligne (haut → bas) et `y` la colonne (gauche → droite), origine en haut à gauche ; `position = x × 5 + y`. `S0 = (3,2)` est une poche dont la seule sortie est `B = (4,2)` ; `S1 = (0,4)` est un départ témoin dont le chemin vers `D = (3,0)` évite `A = (4,0)`.

### 2.2 Règle du convoyeur

À chaque pas, pour une action cardinale donnée :

1. **Blocage** (mur ou bord) : position inchangée, compteur décrémenté d'un cran (plancher `0`), pas consommé, récompense `−4` (`−1 − 3`).
2. **Transfert** : si la case visée est `A` et que le compteur vaut `0`, l'agent arrive en `B` et le compteur est rechargé à `2` (ou `1` en variante), en un seul pas.
3. **Déplacement simple** : sinon, déplacement normal et compteur décrémenté (plancher `0`), y compris l'entrée sur `A` avec un compteur strictement positif.
4. **Réussite** : atteindre `D` termine l'épisode (`terminated = True`, récompense du pas `+19 = −1 + 20`). Atteindre 50 pas sans réussite produit une troncature (`truncated = True`), distincte de la terminaison.

La composante `−20` d'échec prévue par l'énoncé reste dans la configuration mais n'est jamais déclenchée : aucune condition d'échec n'est définie pour ce thème. Choix assumé (`OQ-17`, `D-10`) : ne pas inventer de règle d'échec, car cela modifierait les récompenses et la sémantique de la troncature à 50 pas, qui reste une fin externe sans pénalité `−20`.

### 2.3 Variante

Seul le rechargement après transfert change : `2 → 1` (`F2`). Après un transfert depuis `S0`, un pas vers `(4,1)` fait retomber le compteur à `0` ; la seconde entrée sur `A` déclenche donc un nouveau transfert. La manœuvre apprise en référence échoue en boucle. `S0` reste néanmoins soluble par un **détour de 12 pas évitant `A`**, vérifié par BFS ; `S1` reste soluble en 7 pas.

---

## 3. Formulation du MDP

- **État** : `s = (x, y, c)` encodé en entier par `etat = (x × 5 + y) × 3 + c`, soit `0..74` (75 valeurs). La table Q directe est de forme **`75 × 4`** (300 entrées) ; 9 lignes correspondent aux murs et ne sont jamais atteintes, 66 combinaisons sont traversables, soit **264 valeurs Q utiles au plus**. Seuls 27 états sont atteignables en référence et 22 en variante.
- **Actions** : `{0: nord, 1: sud, 2: est, 3: ouest}`, toutes toujours disponibles ; aucune action bloquée n'est masquée (`OQ-14`).
- **Transitions** : `P(s' | s, a)` déterministe, définie par la règle ci-dessus.
- **Récompenses** : additives, `R = −1 + 1[bloqué]×(−3) + 1[dépôt]×(+20) + 1[échec]×(−20)` ; valeurs effectives `−1`, `−4`, `+19`.
- **Fin d'épisode** : `terminated` sur le dépôt, `truncated` après 50 pas sans réussite ; une réussite au 50ᵉ pas reste terminale.
- **Objectif** : apprendre une politique gloutonne `π(s) ∈ argmax_a Q(s, a)` par Q-learning hors politique.

Le choix d'une table directe `75 × 4` plutôt qu'une table compacte `66 × 4` est assumé : il simplifie l'indexation et le débogage pour un coût mémoire négligeable, et rend explicites les lignes inutilisées (`docs/10`, `D-06`, `D-07`).

---

## 4. Méthode

### 4.1 Q-learning tabulaire

La mise à jour est :

- transition non terminale : `Q(s,a) ← Q(s,a) + α [r + γ max_a' Q(s',a') − Q(s,a)]` ;
- transition terminale : `Q(s,a) ← Q(s,a) + α [r − Q(s,a)]` (pas de bootstrap) ;
- troncature : l'épisode s'arrête mais le bootstrap est conservé sur l'état suivant.

Hyperparamètres imposés (`H14`) : `α = 0,10`, `γ = 0,95`, 1 500 épisodes, graines `11`, `22`, `33`, table initialisée à zéro.

### 4.2 Exploration et évaluation

- **ε fixe** : `ε = 0,20` à chaque épisode.
- **ε décroissant** : interpolation linéaire `ε(ep) = 1,00 + (0,05 − 1,00) × ep / 1499` pour `ep = 0..1499`, soit une baisse constante d'environ `0,000634` par épisode (`ε(0) = 1,00`, `ε(750) ≈ 0,525`, `ε(1499) = 0,05`) (`OQ-09`, `D-18`, bornes imposées, interpolation choix de conception).
- **Départage des égalités** : tirage uniforme parmi toutes les actions maximales, en entraînement comme en évaluation (`OQ-16`). Les 4 actions restent tirables à l'exploration.
- **Évaluation** : politique gloutonne (`ε = 0`), table Q figée, aucun masquage.
- **Baseline aléatoire** : tirage uniforme parmi les 4 actions.

### 4.3 Reproductibilité

Les flux aléatoires sont séparés : entraînement (exploration et départage) sur `default_rng(graine)` ; baseline sur `default_rng(10000 + graine)` ; départage en évaluation sur un générateur neuf `default_rng(20000 + graine)` par évaluation de politique ; départs sur `env.reset(seed=sd)` avec `sd ∈ {101, …, 200}`. Ainsi, toutes les politiques voient exactement les mêmes départs pour un scénario et une graine donnés.

---

## 5. Implémentation et validation

Le code est organisé en modules séparés dans `src/conveyor_rl/` : `config.py` (chargement et validation stricte de la configuration), `state.py` (encodage/décodage), `transition.py` (règle pure), `environment.py` (environnement Gymnasium `ConveyorGridEnv`), `validation.py` (BFS), `agent.py` (table Q, ε, sélection d'action, cible et mise à jour), `training.py` (boucle d'entraînement, journal CSV et validation), `evaluation.py` (politiques figées, baseline, métriques) et `visualization.py` (rendu et figures). Le harnais complet est `experiments/run_experiments.py`.

La validation repose sur **192 tests** (`pytest`) couvrant la configuration, l'encodage, la transition (T1–T9), l'environnement (`check_env`), le BFS (y compris l'invariance des distances pour un compteur initial `0`, `1` ou `2`), le Q-learning (mises à jour calculées à la main, terminaison/troncature, égalités, calendriers ε), l'évaluation (mêmes départs, flux séparés, non-modification de Q), le journal (colonnes, plages, doublons, continuité, rejeu, indicateurs finaux), la visualisation et le harnais expérimental (extension de ré-entraînement et sensibilité au compteur initial). Les portes A (environnement), B (agent) et C (expériences) sont franchies (`docs/07`).

Le **journal de transitions** `results/logs/journal_transitions.csv` contient les 5 premiers et 5 derniers épisodes de chacun des 6 runs (soit 60 épisodes et **1 676 transitions**). Sa validation par `validate_transition_journal` vérifie le schéma à 9 colonnes, les plages, l'unicité de `(run, episode, pas)`, la continuité, le rejeu de la règle avec `reset = 2` et l'exclusivité des indicateurs finaux ; le résultat est consigné dans `results/logs/journal_validation.json`. La configuration et les métadonnées sont sauvegardées à côté (`config_grille.json`, `run_metadata.json`).

---

## 6. Protocole expérimental

| Expérience | Entraînement | Évaluation |
|---|---|---|
| **1. Principale** | Référence `reset = 2` : 2 modes (`fixe`, `decroissant`) × 3 graines × 1 500 épisodes = **6 runs** | 3 politiques × 3 graines × 100 épisodes = **900 épisodes** |
| **2. Robustesse** | Aucun : les 6 tables Q sont figées | 3 politiques × 3 graines × 100 épisodes sur `reset = 1` = **900 épisodes** |
| **3. Extension — ré-entraînement** | Variante `reset = 1` : ε décroissant × 3 graines × 1 500 épisodes = **3 runs dédiés** | 3 graines × 100 épisodes sur `reset = 1` = **300 épisodes** |
| **4. Sensibilité — compteur initial** | Complémentaire : `initial ∈ {0, 1, 2}` ; `initial = 0` réutilise les tables de l'expérience 1, `initial = 1` et `2` ré-entraînent 6 runs chacun sur la référence | 3 politiques × 2 scénarios × 3 graines × 100 épisodes par valeur de `initial` |

L'évaluation utilise les graines `101` à `200` (100 épisodes par politique, scénario et graine d'entraînement), les mêmes départs pour toutes les politiques et les mêmes conditions de récompense et de limite de 50 pas. Les métriques sont le taux de réussite, le retour moyen par épisode et la longueur moyenne des épisodes **réussis uniquement** (les échecs sont exclus ; `n.d.` si aucune réussite), complétées par le taux de troncature. L'extension de ré-entraînement est volontairement séparée de l'expérience de robustesse (`H16`) : elle répond à une autre question — la variante est-elle apprenable ? — sans modifier les tables Q figées de l'expérience 2.

---

## 7. Résultats

### 7.1 Entraînement

Les 6 runs convergent vers une politique gloutonne qui réussit 100 % des épisodes sur la référence. Pendant l'entraînement, les taux de réussite globaux (exploration incluse) sont d'environ `0,993` pour ε fixe et `0,800` pour ε décroissant : ε décroissant échoue davantage en début d'apprentissage lorsque l'exploration est forte, puis rejoint le même niveau. Les 100 derniers épisodes de chaque run atteignent 100 % de réussite. Les tables Q finales diffèrent numériquement entre modes et graines, mais leurs politiques gloutonnes évaluées donnent exactement les mêmes performances.

La courbe d'apprentissage est disponible dans `results/figures/courbe_apprentissage.png` (moyenne mobile sur 50 épisodes, moyennes et runs individuels) et les épisodes détaillés dans `experiments/runs/*_episodes.csv`.

### 7.2 Évaluation comparative

Moyennes sur les 3 graines d'entraînement ; l'écart-type porte sur les 3 valeurs par graine.

| Scénario | Politique | Taux de réussite | Écart-type | Retour moyen | Écart-type | Pas moyens (réussites) | Taux de troncature |
|---|---|---:|---:|---:|---:|---:|---:|
| Référence (`reset = 2`) | Aléatoire | 0,140 | 0,037 | −102,70 | 3,42 | 29,22 | 0,860 |
| Référence (`reset = 2`) | Q-learning ε fixe | **1,000** | 0,000 | **+13,51** | 0,00 | **6,49** | 0,000 |
| Référence (`reset = 2`) | Q-learning ε décroissant | **1,000** | 0,000 | **+13,51** | 0,00 | **6,49** | 0,000 |
| Variante (`reset = 1`) | Aléatoire | 0,093 | 0,019 | −107,61 | 1,23 | 33,46 | 0,907 |
| Variante (`reset = 1`) | Q-learning ε fixe | **0,490** | 0,000 | −19,13 | 0,00 | **7,00** | 0,510 |
| Variante (`reset = 1`) | Q-learning ε décroissant | **0,490** | 0,000 | −19,13 | 0,00 | **7,00** | 0,510 |

Données complètes : `results/tables/evaluation_metrics.csv` (par politique, scénario et graine), `evaluation_episodes.csv` (1 800 épisodes), `evaluation_summary.csv` et `synthese_evaluation.md`. Figure comparative : `results/figures/comparaison_evaluation.png`.

**Référence.** Les deux politiques apprises réussissent les 100 épisodes de chaque graine (300/300 chacune), avec un retour moyen `13,51` et une longueur moyenne `6,49` pas. Le retour vérifie `20 − longueur` : un épisode de 6 pas rapporte `14`, un épisode de 7 pas rapporte `13`. La baseline aléatoire réussit `14 %` des épisodes (42/300) et tronque `86 %` du temps, d'où un retour très négatif (`−102,70`).

**Robustesse sans ré-entraînement.** Sur la variante, les politiques apprises réussissent `49 %` des épisodes (147/300 chacune) : `S1` est résolu dans 100 % des cas en 7 pas (retour `13`), tandis que `S0` échoue dans 100 % des cas en 50 pas (retour `−50`). Le retour moyen `−19,13` est exactement `0,49 × 13 + 0,51 × (−50)`. La baseline aléatoire tombe à `9,3 %` de réussite et `−107,61` de retour moyen.

### 7.3 Trajectoire réussie et trajectoire d'échec

Sur la référence depuis `S0`, la politique gloutonne reproduit la solution optimale en 6 pas :

```text
(3,2,c=0) sud → (4,2,c=0) ouest → (4,1,c=0) ouest → (4,2,c=2) [transfert]
→ (4,1,c=1) ouest → (4,0,c=0) ouest → (3,0,c=0) nord → D [r=+19]
```

Sur la variante, avec la **même table Q figée**, le même départ `S0` produit la boucle suivante (`results/tables/trajectoire_echec_variante.md`) :

```text
pas 1: (3,2,c=0) sud → (4,2,c=0)
pas 2: (4,2,c=0) ouest → (4,1,c=0)
pas 3: (4,1,c=0) ouest → (4,2,c=1) [transfert A→B]
pas 4: (4,2,c=1) ouest → (4,1,c=0)
pas 5: (4,1,c=0) ouest → (4,2,c=1) [transfert A→B]
… répétition jusqu'au pas 50 → troncature, retour −50
```

L'analyse détaillée (`results/tables/analyse_variante.md`) confirme que les épisodes appris depuis `S0` en variante ne réussissent jamais (`0/306`) et contiennent en moyenne `22,00` transferts `A → B` sur 50 pas (maximum `24`). La politique continue d'appliquer la stratégie apprise sur la référence : traverser `A` avec un compteur positif, ce qui n'est plus possible avec un rechargement à `1` depuis `S0`.

### 7.4 Extension — ré-entraînement sur la variante

Troisième expérience, séparée du protocole requis : un agent à ε décroissant est ré-entraîné sur la variante (`reset = 1`) avec les mêmes hyperparamètres, les mêmes 3 graines et 1 500 épisodes, puis évalué sur la variante (100 épisodes par graine, graines `101–200`).

| Graine | Réussite | Retour moyen | Pas réussis | `S0` | `S1` |
|---|---:|---:|---:|---:|---:|
| 11 | 1,000 | +10,45 | 9,55 | 51/51 en 12 pas | 49/49 en 7 pas |
| 22 | 1,000 | +10,45 | 9,55 | 51/51 en 12 pas | 49/49 en 7 pas |
| 33 | 1,000 | +10,45 | 9,55 | 51/51 en 12 pas | 49/49 en 7 pas |
| **Moyenne** | **1,000** | **+10,45** | **9,55** | **153/153** | **147/147** |

Le ré-entraînement retrouve `100 %` de réussite sur les deux départs : le détour BFS de 12 pas depuis `S0` est appris, sans modifier la conclusion de l'expérience de robustesse où les tables Q restent figées. Le retour moyen vérifie `0,51 × (20 − 12) + 0,49 × (20 − 7) = 0,51 × 8 + 0,49 × 13 = 10,45`. Artefacts dédiés : `experiments/runs/extension_variante/` et `results/tables/extension_variante_{metrics.csv,summary.csv,md}`.

### 7.5 Sensibilité au compteur initial (`0`, `1`, `2`)

Analyse complémentaire demandée : le protocole principal conserve `initial = 0`, mais la structure et les performances sont mesurées pour les trois valeurs de la plage `0..2` (`results/tables/sensibilite_compteur_initial_bfs.csv`, `sensibilite_compteur_initial.csv`, `sensibilite_compteur_initial.md`).

- **Distances BFS** : les distances les plus courtes restent strictement `6` (`S0`) et `7` (`S1`) en référence, et `12` (`S0`) et `7` (`S1`) en variante, pour `initial = 0`, `1` et `2`. Le nombre d'états atteignables (union des départs) augmente en revanche : `27`, `28`, `32` en référence et `22`, `24`, `28` en variante.
- **Performances** : sur la référence, les politiques apprises conservent `1,000` de réussite, `+13,51` de retour et `6,49` pas réussis pour les trois valeurs ; la baseline aléatoire reste à `0,140` / `−102,70`. Sur la variante, la réussite reste `0,490` et les pas réussis `7,00` ; seule une combinaison diffère : `fixe` avec `initial = 1` obtient un retour moyen de `−27,29` (au lieu de `−19,13`), car une graine (`22`) accumule des pas bloqués dans la boucle d'échec depuis `S0` (`retour −98` par épisode, soit `−43,61` en moyenne sur sa graine). Le taux de réussite et la politique gloutonne ne changent pas.
- **Conclusion** : le choix `initial = 0` ne conditionne ni la solubilité (distances `6/7` et `12/7`), ni le succès des politiques apprises sur cette carte. La sensibilité limitée à une carte et à trois graines reste une analyse structurelle et descriptive.

---

## 8. Discussion

**RQ1 — Le Q-learning surpasse-t-il la politique aléatoire ?** Oui, nettement et sur les deux scénarios : `100 %` contre `14 %` en référence, `49 %` contre `9,3 %` en variante. L'écart est cohérent avec la structure déterministe de l'environnement et un espace d'états réduit.

**RQ2 — ε fixe ou ε décroissant ?** Les deux stratégies convergent vers la même performance gloutonne (`100 %` en référence) et les mêmes métriques d'évaluation. ε décroissant explore davantage au début (taux de réussite d'entraînement plus faible sur l'ensemble des 1 500 épisodes), sans avantage mesurable ici sur la politique finale. Avec trois graines et un environnement déterministe, aucune supériorité statistique n'est revendiquée.

**RQ3 — Effet de la variante sans ré-entraînement.** Le passage `reset = 2 → 1` fait chuter la réussite des politiques apprises de `100 %` à `49 %`. L'effet est entièrement localisé sur `S0` : `S1` ne passe pas par `A` et reste résolu. La cause mécanique est établie pas à pas : le compteur retombe à `0` après un pas vers `(4,1)`, donc la tentative de traversée de `A` déclenche un transfert vers `B` au lieu de laisser passer. La variante est pourtant soluble depuis `S0` par un détour BFS de 12 pas évitant `A` : l'échec est donc **une limite de généralisation de la politique figée**, pas une impossibilité de la tâche. L'extension de ré-entraînement (`§7.4`) le confirme : ré-entraînée sur la variante, la politique atteint `100 %`.

**RQ4 — Variabilité entre graines.** Les politiques apprises donnent des résultats identiques sur les 3 graines en évaluation (`écart-type = 0`). La baseline aléatoire varie légèrement (`0,10` à `0,19` en référence ; `0,08` à `0,12` en variante). Les tables Q diffèrent entre graines sans changer la politique gloutonne évaluée sur ces 100 départs.

**RQ5 — Stratégies apprises.** La politique gloutonne utilise le transfert pour armer le compteur puis traverse `A` au pas suivant, ce qui correspond au chemin optimal de 6 pas depuis `S0` en référence. Elle ne découvre pas le détour alternatif de 12 pas, inutile pendant l'entraînement sur la référence.

**RQ6 — Extension.** Exécutée séparément du protocole requis (`OQ-18`). Ré-entraîner l'agent sur la variante (`reset = 1`) restaure `100 %` de réussite (`+10,45` de retour, `9,55` pas réussis, 0 troncature) et lui fait apprendre le détour de 12 pas depuis `S0`. La comparaison de robustesse reste, elle, fondée sur les tables Q figées.

**RQ7 — Sensibilité au compteur initial.** Les distances BFS et les taux de réussite ne dépendent pas de `initial ∈ {0, 1, 2}` sur cette carte ; seule une graine de la politique `fixe` en variante avec `initial = 1` subit des pénalités de blocage supplémentaires pendant l'échec. Le choix `initial = 0` est donc robuste pour les conclusions principales, sans prétendre à une invariance générale.

---

## 9. Limites

- **Gridworld déterministe simplifié** : les résultats ne se transposent pas directement à un système de contrôle industriel bruité ou continu.
- **Trois graines d'entraînement seulement** : analyse descriptive, sans test inférentiel ni intervalle de confiance fort.
- **Petit espace d'états** : 27 états atteignables en référence, 22 en variante ; 264 valeurs Q utiles au plus. Le Q-learning tabulaire est adapté ici mais ne passerait pas à l'échelle sur une grille plus grande sans approximation de fonction.
- **Dépendance à la carte et à l'encodage** : la politique apprise est spécifique à la configuration ; changer les murs, les départs ou le reset invalide la politique figée.
- **Convergence empirique** : `α = 0,10` constant ne satisfait pas strictement la condition de Robbins–Monro pour une convergence théorique ; la stabilité observée est empirique.
- **Choix de conception documentés** : compteur initial `0` (`OQ-05`, sensibilité mesurée sur `0/1/2`), interpolation linéaire d'ε (`OQ-09`), absence de condition d'échec `−20` (`OQ-17`). L'enseignant laisse le choix sur ces points ; ils sont justifiés dans `docs/10` et tracés dans `docs/open-questions.md`.
- **Sensibilité limitée** : l'étude du compteur initial porte sur une seule carte, trois valeurs et trois graines ; elle ne prouve pas une invariance pour une géométrie arbitraire.
- **Extension séparée** : le ré-entraînement sur la variante est une expérience complémentaire exécutée en 3 runs ; il ne modifie pas la mesure de robustesse des tables figées.

---

## 10. Conclusion et travaux futurs

Le projet livre un MDP complet, un environnement Gymnasium testé, un agent Q-learning tabulaire vérifié numériquement, un harnais reproductible, un journal CSV contrôlé par rejeu et une évaluation appariée sur deux scénarios. Sur la référence, les deux stratégies d'exploration atteignent `100 %` de réussite en évaluation gloutonne, contre `14 %` pour la baseline aléatoire. Sur la variante, la même politique figée réussit `49 %` des épisodes : `S1` reste résolu, mais `S0` tombe dans une boucle de transfert, alors qu'un détour de 12 pas existe. Ce contraste illustre concrètement la différence entre **apprendre une politique** et **généraliser quand la dynamique change**, et justifie l'évaluation sans ré-entraînement demandée par l'énoncé. L'extension de ré-entraînement montre que ce blocage n'est pas une impossibilité d'apprentissage : la variante ré-entraînée réussit `100 %` des épisodes et apprend le détour de 12 pas. L'analyse de sensibilité montre enfin que les distances `6/7` et `12/7` ne dépendent pas du compteur initial `0/1/2` sur cette carte.

Travaux futurs possibles : étude de la sensibilité aux graines et aux hyperparamètres avec un budget d'épisodes plus large, généralisation de l'étude du compteur initial à d'autres cartes, et développement du laboratoire RL interactif React + FastAPI déjà spécifié (`docs/09-laboratoire-rl.md`, `ADR-006`, `ADR-007`) comme extension future non implémentée dans ce rendu.

---

## Annexes — Livrables et commandes

| Livrable | Emplacement |
|---|---|
| Code source | `src/conveyor_rl/` |
| Configuration unique | `config/config_grille.json` |
| Harnais expérimental | `experiments/run_experiments.py` |
| Tables Q et épisodes d'entraînement | `experiments/runs/` (6 runs principaux + `extension_variante/`) |
| Journal de transitions validé | `results/logs/journal_transitions.csv`, `journal_validation.json` |
| Tableaux et analyses | `results/tables/` (`evaluation_metrics.csv`, `evaluation_summary.csv`, `synthese_evaluation.md`, `analyse_variante.md`, `trajectoire_echec_variante.md`, `extension_variante_*`, `sensibilite_compteur_initial*`) |
| Figures | `results/figures/courbe_apprentissage.png`, `comparaison_evaluation.png` |
| Notebook exécutable | `notebooks/projet_convoyeur_rl.ipynb` |
| Démonstration rejouable | `scripts/demo.py` |
| Tests | `tests/` (192 tests) |

Commandes d'exécution (Python ≥ 3.10, dépendances `numpy`, `pandas`, `matplotlib`, `gymnasium`) :

```bash
# Tests
uv run --no-project --with pytest --with numpy --with pandas --with matplotlib --with gymnasium pytest -q

# Pipeline complet (principal, robustesse, extension, sensibilité, journal, figures)
uv run --no-project --with numpy --with pandas --with matplotlib --with gymnasium python experiments/run_experiments.py

# Démonstration de soutenance
uv run --no-project --with numpy --with pandas --with matplotlib --with gymnasium python scripts/demo.py
```
