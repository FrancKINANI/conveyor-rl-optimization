# Cahier des charges — Convoyeur à transfert différé (Q-learning tabulaire)

| Champ | Valeur |
|---|---|
| **Projet** | `conveyor-rl-optimization` |
| **Type** | Projet individuel de Reinforcement Learning |
| **Étudiant** | Julius |
| **Enseignant** | Non communiqué |
| **Établissement / formation** | Non communiqué |
| **Version** | 0.5 — version finale technique P0–P6 |
| **Date** | 2026-12-30 |
| **Statut** | Version finale technique et documentaire P0–P6 ; champs administratifs non communiqués explicités |
| **Date de rendu** | 2026-12-30 (version finale technique) |
| **Date de soutenance** | Non communiquée |

---

## 1. Objet et contexte

### 1.1 Contexte

Le projet s'inscrit dans un cours de Reinforcement Learning. L'énoncé (`docs/sujet/subject.xlsx`) impose un gridworld 5×5 avec une règle spécifique — le **convoyeur à transfert différé** —, un état enrichi d'un compteur de temporisation, un environnement Gymnasium, un agent de Q-learning tabulaire, une évaluation comparative et une variante du paramètre de la règle.

### 1.2 Objet du document

Ce cahier des charges fixe :

- le besoin et le périmètre du projet ;
- la description fonctionnelle de l'environnement ;
- les exigences fonctionnelles et non fonctionnelles ;
- les livrables attendus ;
- les critères d'évaluation et le planning prévisionnel ;
- les éléments administratifs non communiqués, explicitement signalés.

Il sert de référence pour l'implémentation, la validation et la soutenance.

### 1.3 Portée

**Dans le périmètre**

- Grille discrète 5×5, trois murs, deux départs.
- Cases spéciales `A`, `B` et dépôt `D`.
- Règle de transfert différé et variante du compteur.
- Environnement Gymnasium (`reset`, `step`, espaces, `info`).
- Q-learning tabulaire avec deux stratégies d'exploration.
- Baseline aléatoire et évaluation comparative.
- Métriques, courbe d'apprentissage, journal de transitions CSV.
- Rapport, démonstration orale et documentation de conception.

**Hors périmètre**

- Convoyeur ou robot physique.
- Deep RL (DQN, policy gradient) ou approximation de fonction.
- Coordination multi-agents, pannes stochastiques.
- Généralisation à d'autres cartes ou à des tailles variables.
- Revendication de maturité industrielle.
- Laboratoire RL interactif (React + FastAPI) : extension future cadrée et acceptée pour P7 dans `docs/09-laboratoire-rl.md` et `adr/ADR-006`/`ADR-007`, non développée pour ce rendu.

### 1.4 Définitions

| Terme | Définition |
|---|---|
| Gridworld | Monde à états discrets représenté par une grille. |
| MDP | Processus de décision markovien : états, actions, transitions, récompenses, facteur d'actualisation. |
| État | Ici, le triplet `(x, y, c)` (`x` ligne, `y` colonne, `c` compteur), regroupé en `(position, compteur)` et encodé en entier. |
| Épisode | Suite de pas allant d'un `reset` à une terminaison ou une troncature. |
| Terminaison | Fin réelle de la tâche : atteinte du dépôt. |
| Troncature | Coupure externe à 50 pas alors que la tâche n'est pas terminée. |
| Temporisation | Compteur `0..2` qui autorise ou non le transfert `A → B`. |
| Politique gloutonne | Politique qui choisit une action de valeur Q maximale (ε = 0), avec départage aléatoire uniforme en cas d'égalité. |
| Q-learning tabulaire | Apprentissage hors politique par différence temporelle avec une table `Q(s, a)`. |

---

## 2. Objectifs

### 2.1 Objectif général

Concevoir, implémenter, tester et évaluer un agent de Q-learning tabulaire capable de naviguer dans le gridworld en tenant compte de la règle du convoyeur à transfert différé, puis mesurer l'effet de la variante et des stratégies d'exploration.

### 2.2 Objectifs spécifiques

| ID | Objectif | Indicateur de réussite |
|---|---|---|
| O-1 | Modéliser le MDP | La règle est applicable à tout couple `(état, action)` et rejoue le journal sans erreur |
| O-2 | Implémenter l'environnement Gymnasium | Contrat `reset`/`step` respecté, déterministe sous graine |
| O-3 | Entraîner le Q-learning sur la grille initiale | 2 stratégies d'exploration × 3 graines × 1 500 épisodes = 6 runs |
| O-4 | Évaluer et comparer (principale + robustesse) | 3 politiques × 2 scénarios × 3 graines × 100 épisodes, départs identiques ; sur la variante, tables Q figées sans ré-entraînement |
| O-5 | Interpréter | Un échec expliqué pas à pas ; effet de la variante relié à la règle |
| O-6 | Contrôler le journal | Colonnes, plages, complétude, clé unique, rejeu conformes |
| O-7 | Restituer et défendre | Rapport court + démonstration rejouable + mise à jour Q expliquée |

### 2.3 Critères de réussite

1. Chaque exigence de l'énoncé possède une implémentation traçable ou une raison documentée d'exclusion.
2. Les tests de transition passent, y compris les cas limites autour de `A`, du compteur et des murs.
3. Les runs sont reproductibles à graine, code et dépendances identiques.
4. La baseline aléatoire et les agents appris sont évalués dans les mêmes conditions.
5. Les conclusions sont étayées par des résultats réexécutés et les limites sont énoncées.

---

## 3. Description fonctionnelle

### 3.1 Grille

Coordonnées `(x, y)` (`x` ligne de haut en bas, `y` colonne de gauche à droite), origine en haut à gauche, grille 5×5 ; `position = x × 5 + y`.

| Élément | Coordonnées | Indice `position` |
|---|---|---|
| Murs | (2,2), (3,1), (3,3) | 12, 16, 18 |
| `A` — entrée du convoyeur | (4,0) | 20 |
| `B` — sortie du convoyeur | (4,2) | 22 |
| `D` — dépôt | (3,0) | 15 |
| Départ `S0` | (3,2) | 17 |
| Départ `S1` | (0,4) | 4 |

```text
        y0   y1   y2   y3   y4
x0       .    .    .    .   S1
x1       .    .    .    .    .
x2       .    .    #    .    .
x3       D    #   S0    #    .
x4       A    .    B    .    .
```

`S0` est enfermé dans une poche fermée par les murs (2,2), (3,1) et (3,3) ; sa seule sortie est `B`. `S1` est un départ témoin dont le chemin vers `D` ne touche pas `A`.

**Statut de ces coordonnées.** Elles sont un **choix de conception** (`OQ-01`), pas une transcription du sujet : le classeur impose seulement la grille 5×5, trois murs, deux départs, le convoyeur `A → B`, le dépôt et une réussite en 6–16 pas. La construction de la carte, la méthode de choix des positions et la validation par recherche BFS sont détaillées dans `docs/04-environment-specification.md` §4.2 : distances minimales 6/7 pas en référence (`reset = 2`) et 12/7 pas en variante (`reset = 1`).

### 3.2 Règle de transfert différé

À chaque pas, l'agent choisit une action cardinale. La transition est déterministe :

1. **Blocage** : si la case visée est un mur ou sort de la grille, la position ne change pas, le compteur est décrémenté (plancher 0) et la récompense est `−1 − 3 = −4`.
2. **Transfert** : sinon, si la case visée est `A` et que le compteur courant (avant le pas) vaut `0`, l'agent est transporté en `B` et le compteur est remis à `reset` (`2` en référence, `1` en variante).
3. **Déplacement simple** : sinon (y compris entrer sur `A` avec un compteur positif, ou arriver sur `B`), l'agent se déplace normalement et le compteur est décrémenté (plancher 0).
4. **Réussite** : si la position après transition est `D`, l'épisode se termine (`terminated = True`).

**Encodage de l'état :** `position = x × 5 + y`, `etat = position × 3 + compteur`, soit 75 valeurs encodées (`0..74`), décodage `divmod(etat, 3)`. La table Q directe est de forme **`75 × 4`** ; 9 lignes correspondent aux trois murs (`positions 12, 16, 18` × 3 compteurs) et ne sont jamais atteintes. Les 66 autres combinaisons portent sur des cases traversables, dont **27 seulement sont atteignables** depuis les départs en référence (22 en variante).

![Règle de transition d'un pas (step)](diagrammes/workflow-regle-transition.svg)

*Figure 1 — Règle de transition d'un pas (`step`) : ordre des tests, branches et drapeaux de fin. Source : `docs/04-environment-specification.md` §4.5.*

### 3.3 Variante

Seul le paramètre de reset change : après un transfert, le compteur est remis à **`1`** au lieu de `2`.

Conséquence : depuis `S0`, après le transfert, un pas vers `(4,1)` fait retomber le compteur à `0` ; la seconde entrée sur `A` déclenche donc un nouveau transfert. La manœuvre en deux entrées sur `A` apprise sur la référence échoue alors en boucle `A → B`. **`S0` reste néanmoins soluble** grâce à un détour de 12 pas qui contourne `A` (vérifié par BFS) ; `S1` reste soluble en 7 pas. L'expérience de robustesse mesure cet effet : la politique figée entraînée sur la référence réussit 100 % en référence mais 49 % en variante (49/49 sur `S1`, 0/51 sur `S0` par graine et par politique), où elle reste bloquée dans la boucle `B ↔ (4,1) → A → B` sans exploiter le détour (`rapport.md`, `results/tables/analyse_variante.md`).

### 3.4 Fins d'épisode

| Situation | `terminated` | `truncated` |
|---|---|---|
| Atteinte du dépôt `D` | `True` | `False` |
| Atteinte du dépôt au 50ᵉ pas | `True` | `False` |
| 50 pas écoulés sans réussite | `False` | `True` |

![Cycle de vie d'un épisode d'entraînement](diagrammes/lifecycle-episode.svg)

*Figure 2 — Cycle de vie d'un épisode : `reset`, pas en cours, réussite (`terminated`) ou troncature (`truncated`).*

### 3.5 Récompenses

L'énoncé (`H9`) définit des **composantes additives** : `−1` par action, `−3` supplémentaires pour un déplacement bloqué, `+20` supplémentaires en cas de réussite et `−20` supplémentaires si la règle du sujet provoque un échec. La configuration stocke ces composantes (`pas`, `bloque`, `reussite`, `echec`) et le code les additionne :

```text
r = r_pas + 1[bloqué] × r_bloque + 1[dépôt atteint] × r_reussite + 1[échec du sujet] × r_echec
```

| Situation | Calcul | Récompense effective du pas |
|---|---|---:|
| Pas normal | `−1` | `−1` |
| Pas bloqué | `−1 + (−3)` | `−4` |
| Réussite (pas terminal) | `−1 + 20` | `+19` |
| Échec défini par le sujet | `−1 + (−20)` | `−21` — **non déclenché** : aucune condition d'échec n'est définie pour ce thème ; choix documenté de ne pas en inventer (`OQ-17` résolu) |

### 3.6 Architecture du système

![Architecture du système d'apprentissage](diagrammes/architecture-systeme-rl.svg)

*Figure 3 — Architecture du système : configuration JSON, harnais expérimental, agent Q-learning, environnement Gymnasium et artefacts.*

### 3.7 Pipeline expérimental

![Pipeline expérimental — de la configuration aux artefacts](diagrammes/dataflow-pipeline-experimental.svg)

*Figure 4 — Pipeline expérimental : entraînement, politiques figées, évaluation comparative et artefacts produits.*

---

## 4. Modélisation MDP

- **État** : `s = (x, y, c)` (`x` ligne, `y` colonne, `c` compteur) encodé en entier (`position = x × 5 + y`, `etat = position × 3 + compteur`), 75 valeurs encodées ; table Q directe `75 × 4` (9 lignes de murs inutilisées, 66 combinaisons traversables, 264 valeurs Q utiles au plus, 27 états atteignables en référence).
- **Actions** : `A = {0: nord, 1: sud, 2: est, 3: ouest}`, les 4 actions restent toujours sélectionnables (aucun masquage des actions bloquées).
- **Transition** : `P(s' | s, a)` déterministe, définie en §3.2 ; table de vérité autour de `A` dans `docs/04-environment-specification.md` §4.5.
- **Récompense** : `R(s, a, s')` additive, définie en §3.5.
- **Facteur d'actualisation** : `γ = 0,95`.
- **Retour** : `G = Σ γ^t r_(t+1)`.
- **Objectif** : trouver une politique gloutonne `π(s) ∈ argmax_a Q(s, a)`.

**Mise à jour Q-learning** :

- transition non terminale : `Q(s,a) ← Q(s,a) + α [r + γ max_a' Q(s',a') − Q(s,a)]` ;
- transition terminale : `Q(s,a) ← Q(s,a) + α [r − Q(s,a)]` ;
- troncature : l'épisode s'arrête mais l'état suivant conserve une valeur → bootstrap conservé.

---

## 5. Exigences

### 5.1 Exigences fonctionnelles

| ID | Exigence | Critère d'acceptation |
|---|---|---|
| FR-01 | Grille 5×5. | Dimensions exactes. |
| FR-02 | Trois murs en (2,2), (3,1), (3,3). | Coordonnées dans la config et le rendu. |
| FR-03 | Deux départs en (3,2) et (0,4). | `reset` peut tirer l'un ou l'autre ; `options` permet de forcer. |
| FR-04 | `A` en (4,0), `B` en (4,2), dépôt en (3,0). | Coordonnées dans la config. |
| FR-05 | Quatre actions : nord, sud, est, ouest. | `action_space = Discrete(4)`. |
| FR-06 | État = `(x, y, c)` (`x` ligne, `y` colonne, `c` compteur) encodé en entier sur 75 valeurs ; table Q directe `75 × 4`. | `position = x × 5 + y`, `etat = position × 3 + compteur`, décodage bijectif ; 9 lignes de murs jamais atteintes. |
| FR-07 | Entrer sur `A` avec compteur 0 transfère vers `B` et remet le compteur à `reset` (`2`). | Transition testée ; `transferred = True`. |
| FR-08 | Tout pas sans transfert décrémente le compteur (plancher 0), y compris un pas bloqué. | Tests de décrément. |
| FR-09 | Entrer sur `A` avec compteur > 0 ne transfère pas et permet de traverser `A`. | Test de traversée puis réussite. |
| FR-10 | API Gymnasium : `reset(seed, options)` et `step(action)` en 5-uplet. | Espaces, types et signature conformes. |
| FR-11 | Action bloquée : position inchangée, pas consommé, récompense `−4`. | Test dédié. |
| FR-12 | Récompenses additives : composantes `−1` par action, `−3` si bloqué, `+20` si réussite, `−20` si échec du sujet (effectif : `−1`, `−4`, `+19`, `−21` non déclenché). | Barème centralisé dans la config avec convention `additive` ; tests T6, T7, T9. |
| FR-13 | Réussite → `terminated` ; 50 pas → `truncated` ; réussite au 50ᵉ pas → `terminated`. | Tests de fin d'épisode. |
| FR-14 | Q-learning tabulaire `(75 × 4)` initialisé à zéro, `α = 0,10`, `γ = 0,95`, 1 500 épisodes, graines `11`, `22`, `33`. | Valeurs dans la config et le code. |
| FR-15 | Exploration : ε fixe `0,20` et ε décroissant de `1,00` à `0,05` par interpolation linéaire `ε(ep) = 1,00 + (0,05 − 1,00) × ep / 1499` (baisse constante d'environ `0,000634` par épisode, choix de conception) ; départage aléatoire uniforme des égalités entre toutes les actions maximales, en entraînement et en évaluation. | Deux runs par graine ; calendrier documenté et vérifié (`OQ-09` et `OQ-16` résolus). |
| FR-16 | La mise à jour Q distingue `terminated` et `truncated`. | Test numérique des cibles. |
| FR-17 | Évaluation : 3 politiques × 2 scénarios, 100 épisodes par politique et par graine, graines `101–200`, départs identiques, flux aléatoires séparés (actions de la baseline et départage en évaluation). | Protocole vérifié ; mêmes départs entre politiques. |
| FR-18 | Variante : reset `2 → 1` uniquement ; réévaluation des 3 politiques avec le même protocole, sans ré-entraînement ; solution toujours possible. | Config variante ; tables figées ; BFS 12/7 pas sur la variante. |
| FR-19 | Métriques : taux de réussite, récompense cumulée moyenne, pas moyens parmi les réussites ; courbe et tableau par scénario. | Métriques calculées et affichées. |
| FR-20 | Journal CSV : `run, episode, pas, etat, action, recompense, etat_suivant, termine, tronque` ; contrôles de plage, complétude, unicité, continuité, rejeu. | Tous les contrôles passent. |
| FR-21 | Livrables : notebook exécutable, config JSON, CSV, courbe, bilan, dépendances et commande d'exécution. | Produits et référencés dans `README.md`, `rapport.md` et `results/`. |
| FR-22 | Démonstration : trajectoire rejouée, mise à jour Q expliquée, comparaison grille initiale / variante. | Script `scripts/demo.py` exécuté sans erreur ; fiche `docs/08` §8.4. |

### 5.2 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| NFR-01 | Transitions déterministes pour un état et une action fixés. |
| NFR-02 | Reproductibilité par graines explicites. |
| NFR-03 | Environnement indépendant de l'agent. |
| NFR-04 | Règles de transition testées unitairement avant entraînement. |
| NFR-05 | Entraînement et évaluation séparés. |
| NFR-06 | Évaluation d'une politique apprise en sélection gloutonne (ε = 0), avec tirage uniforme parmi les actions maximales en cas d'égalité et flux aléatoire d'actions dédié ; tables Q figées. |
| NFR-07 | Configuration, graine et métriques enregistrées pour chaque run. |
| NFR-08 | Distinction explicite terminaison / troncature. |
| NFR-09 | Coordonnées et règles configurables, non codées en dur. |
| NFR-10 | Conclusions étayées par des résultats mesurés. |

### 5.3 Contraintes

| ID | Contrainte |
|---|---|
| C-01 | Travail individuel. |
| C-02 | Python ≥ 3,10 ; dépendances limitées à `numpy`, `pandas`, `matplotlib`, `gymnasium`. |
| C-03 | Pas de Deep RL. |
| C-04 | Paramètres dans `config/config_grille.json`. |
| C-05 | Notebook exécutable de bout en bout. |
| C-06 | Résultats issus d'une exécution réelle. |
| C-07 | Exécution complète en quelques minutes sur CPU (≈ 1 min). |

### 5.4 Hypothèses et choix documentés

- **Confirmé par le classeur** : grille 5×5, 3 murs, 2 départs, 4 actions, compteur `0..2`, récompenses additives `−1`/`−3`/`+20`/`−20`, limite de 50 pas, 1 500 épisodes, graines `11/22/33`, ε `0,20` et `1,00 → 0,05`, 100 épisodes d'évaluation avec graines `101–200`, variante reset `2 → 1`, réévaluation des politiques figées sur la variante.
- **Choix de conception tranchés et documentés** (l'enseignant laisse liberté sur ces points) : coordonnées de la carte (`OQ-01`), compteur initial `0` avec sensibilité `0/1/2` mesurée (`OQ-05`), tirage uniforme des départs (`OQ-11`), interpolation linéaire d'ε entre les bornes (`OQ-09`), départage aléatoire uniforme des égalités en entraînement et en évaluation (`OQ-16`), avec flux d'actions dédié en évaluation.
- **Condition d'échec `−20`** : aucune règle d'échec n'est définie pour ce thème ; choix documenté de ne pas en inventer et de conserver la composante configurée mais non déclenchée ; la troncature à 50 pas reste une fin externe sans `−20` (`OQ-17` résolu).
- Le protocole impose de **réévaluer** les politiques figées sur la variante ; le ré-entraînement sur la variante est une **extension** distincte, **exécutée** et présentée séparément (`OQ-18` résolu : `100 %` de réussite, `+10,45` de retour, détour de 12 pas appris).
- Identité étudiante renseignée ; enseignant, établissement, date de soutenance et pondérations non communiqués : explicités au §10.

---

## 6. Livrables

| Livrable | Format | Emplacement | Statut |
|---|---|---|---|
| Notebook exécutable | `.ipynb` | `notebooks/projet_convoyeur_rl.ipynb` | Exécuté de bout en bout par `nbconvert` |
| Configuration de la grille | JSON | `config/config_grille.json` | Créée |
| Journal de transitions | CSV | `results/logs/journal_transitions.csv` | Produit et validé (1 676 transitions, 60 épisodes, rejeu conforme) |
| Courbe d'apprentissage | PNG | `results/figures/courbe_apprentissage.png` | Produite |
| Code source du moteur RL | Python | `src/conveyor_rl/` | Implémenté et testé (192 tests) |
| Analyses complémentaires | CSV / Markdown | `results/tables/extension_variante*`, `results/tables/sensibilite_compteur_initial*` | Extension de ré-entraînement et sensibilité `0/1/2` produites |
| Tests | Python | `tests/` | Écrits et passants |
| Bilan / rapport court | Markdown | `rapport.md` + fiche `docs/08-report-and-defense.md` | Rédigé ; PDF optionnel non généré |
| Démonstration orale | Soutenance | `scripts/demo.py` | Script rejoué sans erreur ; présentation orale à préparer |
| Documentation de conception | Markdown | `docs/`, `adr/`, `plan.md`, `tasks.md` | Existe |
| Diagrammes (SVG + HTML interactif) | SVG / HTML | `docs/diagrammes/` | Existe |
| Cahier des charges | Markdown | `docs/cahier-des-charges.md` | Finalisé (version technique ; mentions non communiquées explicitées) |

---

## 7. Critères d'évaluation (barème)

Le classeur de l'énoncé liste les critères suivants, sur un total de 20 :

| # | Critère | Preuve attendue | Statut |
|---|---|---|---|
| 1 | Modélisation des états, des actions et des récompenses | `docs/03-problem-formalization.md`, config, tests | Fait — état/actions/récompenses implémentés et testés (`tests/test_state.py`, `test_transition.py`, `test_agent.py`) |
| 2 | Environnement Gymnasium et règle spécifique | Implémentation, tests de transition | Fait — `ConveyorGridEnv`, tests T1–T9 et `check_env` (Porte A franchie) |
| 3 | Entraînement Q-learning et exploration | Implémentation, `docs/05-learning-agent.md` | Fait — 6 runs reproductibles, mises à jour vérifiées, Porte B franchie |
| 4 | Évaluation, comparaison et interprétation | `docs/06-experimental-protocol.md`, runs, rapport | Fait — 1 800 épisodes évalués, 1 676 transitions journalisées, analyse de la variante (`rapport.md`, Porte C franchie) |
| 5 | Contrôles et journal des transitions | Tests, CSV contrôlé | Fait — `validate_transition_journal`, `results/logs/journal_validation.json` |
| 6 | Démonstration et explications | `docs/08-report-and-defense.md`, soutenance | Fait — `rapport.md`, `scripts/demo.py`, fiche `docs/08` §8.4, notebook exécuté (Porte D franchie) |
| | **Total /20** | Pondération détaillée non fournie dans le classeur (6 critères listés) | |

---

## 8. Planning prévisionnel

| Phase | Contenu | Échéance | Statut |
|---|---|---|---|
| P0 — Vérification de l'énoncé | Résoudre les questions ouvertes, transcrire les valeurs | Non renseignée | Fait — OQ-05/09/17/18 tranchés et documentés |
| P1 — Gel de la spécification | MDP, grille, récompenses, contrats, ADR | Non renseignée | Fait (documentation) — validé |
| P2 — Environnement | Implémentation + tests (Porte A) | Non renseignée | Fait — Porte A franchie |
| P3 — Agent Q-learning | Implémentation + tests (Porte B) | Non renseignée | Fait — Porte B franchie |
| P4 — Expériences | Runs, évaluation, CSV, courbe, analyse (Porte C) | Non renseignée | Fait — Porte C franchie |
| P5 — Rapport et soutenance | Rapport, démonstration, réponses (Porte D) | Non renseignée | Fait — Porte D franchie |
| P6 — Relecture et rendu | Vérification finale et dépôt | 2026-12-30 | Fait — clôturé le 30 décembre 2026 (portes A–D franchies ; version technique et documentaire finalisée) |

Détail opérationnel : `plan.md` et `tasks.md`.

---

## 9. Suivi et gouvernance

- **Questions ouvertes et décisions** : `docs/open-questions.md` (`OQ-01` à `OQ-23`).
- **Traçabilité** : `docs/traceability-matrix.md`.
- **Justification des choix** : `docs/10-justification-des-choix.md` (décisions `D-01` à `D-29`, alternatives et conséquences).
- **Décisions d'architecture** : `adr/ADR-001` à `ADR-005` (acceptées) ; `ADR-006` et `ADR-007` (acceptées pour le laboratoire P7 futur, non implémenté).
- **Plan et tâches** : `plan.md`, `tasks.md`.
- **Diagrammes** : `docs/diagrammes/README.md` (SVG et HTML interactif ; sources Archify locales non versionnées).
- **Points de revue avec l'enseignant** : non renseignés.

---

## 10. Éléments à compléter

**Valeurs confirmées dans le classeur (`subject.xlsx`) :**

- [x] Grille 5×5, exactement 3 murs, 2 départs (`H7`) ; 4 actions nord/sud/est/ouest (`H7`).
- [x] Compteur `0..2`, transfert `A → B` si compteur `0`, reset à `2` puis décrément à chaque pas sans transfert (`C2`, `D2`, `E2`) ; variante reset `2 → 1` (`F2`).
- [x] Récompenses additives `−1` par action, `−3` si bloqué, `+20` si réussite, `−20` si échec du sujet (`H9`) ; action bloquée garde la position et consomme un pas (`H10`).
- [x] Limite de 50 actions en troncature (`H10`) ; 1 500 épisodes par configuration et par graine, graines `11/22/33`, `α = 0,10`, `γ = 0,95`, ε fixe `0,20` et ε `1,00 → 0,05` (`H14`).
- [x] 100 épisodes par politique et par graine d'entraînement, graines d'évaluation `101–200`, mêmes départs, flux aléatoires séparés (`H15`).
- [x] Variante réévaluée avec le même protocole, solution toujours possible (`H16`).
- [x] Colonnes du journal CSV et contrôles de plages, champs manquants et unicité (`H20`).

**Points à compléter (administratif) ou tranchés :**

- [x] Identité : étudiant `Julius` ; enseignant et établissement non communiqués.
- [x] Dates : version finale technique datée du 30 décembre 2026 ; date de soutenance non communiquée.
- [x] Pondération détaillée du barème sur 20 : non fournie dans le classeur (les 6 critères sont listés sans poids visibles).
- [x] Condition d'échec `−20` : aucune condition inventée, composante conservée mais non déclenchée (`OQ-17` résolu).
- [x] Choix de conception documentés : compteur initial `0` avec sensibilité `0/1/2` (`OQ-05`), interpolation linéaire d'ε (`OQ-09`), coordonnées de la carte (`OQ-01`), tirage uniforme des départs (`OQ-11`).
- [x] Rapport court rédigé (`rapport.md`), notebook exécuté et démonstration rejouée (`scripts/demo.py`).
- [x] Extension « ré-entraînement sur la variante » exécutée et intégrée séparément (`OQ-18` : `100 %` de réussite, `+10,45` de retour, `9,55` pas réussis).
- [x] Format du rapport : Markdown livré (`rapport.md`) ; PDF non généré (non demandé dans les livrables disponibles).
- [x] Démonstration orale : script rejouable `scripts/demo.py` et fiche `docs/08` ; durée et modalités non communiquées.
- [x] Politique de diffusion / licence du dépôt : non précisée dans le dépôt existant.
- [x] Clôture P6 : version finale technique et documentaire validée le 30 décembre 2026 ; champs non communiqués explicités ci-dessus.

**Extension future (hors rendu actuel).** Le laboratoire RL interactif est décrit dans `docs/09-laboratoire-rl.md` (exigences `LAB-FR-xx` / `LAB-NFR-xx`, architecture React + FastAPI, persistance des runs). Son cadrage est tranché (`OQ-19` à `OQ-23` : grille fixe 5×5, SQLite + fichiers par run avec volumes Docker persistants, polling HTTP en V1, application locale conteneurisée Docker, mode sujet strict par défaut avec mode libre signalé « hors sujet ») et les ADR-006/007 sont acceptés pour P7. Le frontend ne réimplémente jamais les règles du convoyeur ni le Q-learning : il interroge exclusivement le moteur Python via l'API. Le laboratoire n'est pas implémenté et ne fait pas partie des livrables de ce rendu.

---

## 11. Annexes

### A. Grille

```text
        y0   y1   y2   y3   y4
x0       .    .    .    .   S1
x1       .    .    .    .    .
x2       .    .    #    .    .
x3       D    #   S0    #    .
x4       A    .    B    .    .
```

### B. Paramètres clés

| Paramètre | Valeur |
|---|---|
| Taille de grille | 5 × 5 |
| États encodés | 75 valeurs ; table Q directe `75 × 4` (9 lignes de murs inutilisées, 66 états utiles soit 264 valeurs Q utiles au plus, 27 états atteignables en référence, 22 en variante) |
| Actions | 4, toujours sélectionnables (aucun masquage) |
| Compteur | `0..2`, initial `0` (choix de conception) |
| Reset après transfert | `2` (référence) / `1` (variante) |
| Récompenses additives | Composantes `−1`, `−3`, `+20`, `−20` ; effectif `−1` normal, `−4` bloqué, `+19` réussite, `−21` échec non déclenché |
| Limite d'épisode | 50 pas (troncature) |
| `α` / `γ` | `0,10` / `0,95` |
| Épisodes d'entraînement | 1 500 |
| Graines d'entraînement | `11`, `22`, `33` |
| ε fixe / décroissant | `0,20` / `1,00 → 0,05` |
| Évaluation | 100 épisodes × graines `101–200` |

### C. Références

- Énoncé : `docs/sujet/subject.xlsx`
- API Gymnasium : <https://gymnasium.farama.org/api/env/>
- Tutoriel Q-learning : <https://gymnasium.farama.org/tutorials/training_agents/frozenlake_q_learning/>
- Terminaison et troncature : <https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/>
