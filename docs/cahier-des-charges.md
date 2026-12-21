# Cahier des charges — Convoyeur à transfert différé (Q-learning tabulaire)

| Champ | Valeur |
|---|---|
| **Projet** | `conveyor-rl-optimization` |
| **Type** | Projet individuel de Reinforcement Learning |
| **Étudiant** | [À compléter] |
| **Enseignant** | [À compléter] |
| **Établissement / formation** | [À compléter] |
| **Version** | 0.1 — brouillon |
| **Date** | 2026-12-21 |
| **Statut** | À valider avec l'enseignant |
| **Date de rendu** | [À compléter] |
| **Date de soutenance** | [À compléter] |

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
- les éléments restant à compléter avec l'enseignant.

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

### 1.4 Définitions

| Terme | Définition |
|---|---|
| Gridworld | Monde à états discrets représenté par une grille. |
| MDP | Processus de décision markovien : états, actions, transitions, récompenses, facteur d'actualisation. |
| État | Ici, le couple `(position, compteur)` encodé en entier. |
| Épisode | Suite de pas allant d'un `reset` à une terminaison ou une troncature. |
| Terminaison | Fin réelle de la tâche : atteinte du dépôt. |
| Troncature | Coupure externe à 50 pas alors que la tâche n'est pas terminée. |
| Temporisation | Compteur `0..2` qui autorise ou non le transfert `A → B`. |
| Politique gloutonne | Politique qui choisit une action de valeur Q maximale (ε = 0). |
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
| O-3 | Entraîner le Q-learning | 2 configurations × 3 graines × 1 500 épisodes |
| O-4 | Évaluer et comparer | 3 politiques × 2 scénarios × 3 graines × 100 épisodes, départs identiques |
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

Coordonnées `(ligne, colonne)`, origine en haut à gauche, grille 5×5.

| Élément | Coordonnées | Indice `position` |
|---|---|---|
| Murs | (2,2), (3,1), (3,3) | 12, 16, 18 |
| `A` — entrée du convoyeur | (4,0) | 20 |
| `B` — sortie du convoyeur | (4,2) | 22 |
| `D` — dépôt | (3,0) | 15 |
| Départ `S0` | (3,2) | 17 |
| Départ `S1` | (0,4) | 4 |

```text
        c0   c1   c2   c3   c4
r0       .    .    .    .   S1
r1       .    .    .    .    .
r2       .    .    #    .    .
r3       D    #   S0    #    .
r4       A    .    B    .    .
```

`S0` est enfermé dans une poche fermée par les murs (2,2), (3,1) et (3,3) ; sa seule sortie est `B`. `S1` est un départ témoin dont le chemin vers `D` ne touche pas `A`.

### 3.2 Règle de transfert différé

À chaque pas, l'agent choisit une action cardinale. La transition est déterministe :

1. **Blocage** : si la case visée est un mur ou sort de la grille, la position ne change pas, le compteur est décrémenté (plancher 0) et la récompense est `−1 − 3 = −4`.
2. **Transfert** : sinon, si la case visée est `A` et que le compteur vaut `0`, l'agent est transporté en `B` et le compteur est remis à `reset` (`2` en référence, `1` en variante).
3. **Déplacement simple** : sinon (y compris entrer sur `A` avec un compteur positif, ou arriver sur `B`), l'agent se déplace normalement et le compteur est décrémenté (plancher 0).
4. **Réussite** : si la position après transition est `D`, l'épisode se termine (`terminated = True`).

**Encodage de l'état :** `etat = position × 3 + compteur`, soit 75 états (`0..74`), décodage `divmod(etat, 3)`.

![Règle de transition d'un pas (step)](diagrammes/workflow-regle-transition.svg)

*Figure 1 — Règle de transition d'un pas (`step`) : ordre des tests, branches et drapeaux de fin. Source : prototype v1.*

### 3.3 Variante

Seul le paramètre de reset change : après un transfert, le compteur est remis à **`1`** au lieu de `2`.

Conséquence : depuis `S0`, après le transfert, un pas vers (4,1) fait retomber le compteur à `0` ; la seconde entrée sur `A` déclenche donc un nouveau transfert. `S0` devient insoluble. `S1` reste soluble car son chemin n'utilise pas `A`. Le taux de réussite global attendu sur la variante est donc d'environ **50 %**.

### 3.4 Fins d'épisode

| Situation | `terminated` | `truncated` |
|---|---|---|
| Atteinte du dépôt `D` | `True` | `False` |
| Atteinte du dépôt au 50ᵉ pas | `True` | `False` |
| 50 pas écoulés sans réussite | `False` | `True` |

![Cycle de vie d'un épisode d'entraînement](diagrammes/lifecycle-episode.svg)

*Figure 2 — Cycle de vie d'un épisode : `reset`, pas en cours, réussite (`terminated`) ou troncature (`truncated`).*

### 3.5 Récompenses

| Situation | Récompense du pas |
|---|---:|
| Pas normal | `−1` |
| Pas bloqué | `−4` |
| Réussite (pas terminal) | `+19` |
| Échec défini par le sujet | `−21` — **non déclenché** : aucune condition d'échec n'est définie pour ce thème |

### 3.6 Architecture du système

![Architecture du système d'apprentissage](diagrammes/architecture-systeme-rl.svg)

*Figure 3 — Architecture du prototype v1 : configuration JSON, harnais expérimental, agent Q-learning, environnement Gymnasium et artefacts.*

### 3.7 Pipeline expérimental

![Pipeline expérimental — de la configuration aux artefacts](diagrammes/dataflow-pipeline-experimental.svg)

*Figure 4 — Pipeline expérimental : entraînement, politiques figées, évaluation comparative et artefacts produits.*

---

## 4. Modélisation MDP

- **État** : `s = (position, compteur)` encodé en entier, 75 valeurs.
- **Actions** : `A = {0: nord, 1: sud, 2: est, 3: ouest}`.
- **Transition** : `P(s' | s, a)` déterministe, définie en §3.2.
- **Récompense** : `R(s, a, s')`, définie en §3.5.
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
| FR-06 | État = `(position, compteur)` encodé en entier sur 75 valeurs. | `etat = position × 3 + compteur`, décodage bijectif. |
| FR-07 | Entrer sur `A` avec compteur 0 transfère vers `B` et remet le compteur à `reset` (`2`). | Transition testée ; `transferred = True`. |
| FR-08 | Tout pas sans transfert décrémente le compteur (plancher 0), y compris un pas bloqué. | Tests de décrément. |
| FR-09 | Entrer sur `A` avec compteur > 0 ne transfère pas et permet de traverser `A`. | Test de traversée puis réussite. |
| FR-10 | API Gymnasium : `reset(seed, options)` et `step(action)` en 5-uplet. | Espaces, types et signature conformes. |
| FR-11 | Action bloquée : position inchangée, pas consommé, récompense `−4`. | Test dédié. |
| FR-12 | Récompenses : `−1` par pas, `−3` si bloqué, `+20` si réussite, `−20` si échec du sujet. | Barème centralisé dans la config. |
| FR-13 | Réussite → `terminated` ; 50 pas → `truncated` ; réussite au 50ᵉ pas → `terminated`. | Tests de fin d'épisode. |
| FR-14 | Q-learning tabulaire `(75 × 4)`, `α = 0,10`, `γ = 0,95`, 1 500 épisodes, graines `11`, `22`, `33`. | Valeurs dans la config et le code. |
| FR-15 | Exploration : ε fixe `0,20` et ε décroissant `1,00 → 0,05`. | Deux runs par graine ; calendrier documenté. |
| FR-16 | La mise à jour Q distingue `terminated` et `truncated`. | Test numérique des cibles. |
| FR-17 | Évaluation : 3 politiques × 2 scénarios, 100 épisodes par politique et par graine, graines `101–200`, départs identiques, flux aléatoire séparé pour la baseline. | Protocole vérifié ; mêmes départs entre politiques. |
| FR-18 | Variante : reset `2 → 1` uniquement ; réévaluation des 3 politiques avec le même protocole. | Config variante ; tables figées. |
| FR-19 | Métriques : taux de réussite, récompense cumulée moyenne, pas moyens parmi les réussites ; courbe et tableau par scénario. | Métriques calculées et affichées. |
| FR-20 | Journal CSV : `run, episode, pas, etat, action, recompense, etat_suivant, termine, tronque` ; contrôles de plage, complétude, unicité, continuité, rejeu. | Tous les contrôles passent. |
| FR-21 | Livrables : notebook exécutable, config JSON, CSV, courbe, bilan, dépendances et commande d'exécution. | Présents dans le dépôt et référencés. |
| FR-22 | Démonstration : trajectoire rejouée, mise à jour Q expliquée, comparaison grille initiale / variante. | Script de démonstration rejouable. |

### 5.2 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| NFR-01 | Transitions déterministes pour un état et une action fixés. |
| NFR-02 | Reproductibilité par graines explicites. |
| NFR-03 | Environnement indépendant de l'agent. |
| NFR-04 | Règles de transition testées unitairement avant entraînement. |
| NFR-05 | Entraînement et évaluation séparés. |
| NFR-06 | Évaluation en politique gloutonne (ε = 0). |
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

### 5.4 Hypothèses et points à confirmer

- L'environnement est **déterministe** (confirmé par la règle de l'énoncé).
- La condition d'échec qui déclencherait `−20` n'est pas définie pour ce thème → **à confirmer** avec l'enseignant.
- La décroissance d'ε est **linéaire** entre `1,00` et `0,05` (interprétation retenue ; à confirmer si l'énoncé ne fixe que les bornes).
- Le protocole impose de **réévaluer** les politiques figées sur la variante ; le ré-entraînement sur la variante est une **extension** distincte.
- Identité, dates et pondérations du barème : **à compléter** (voir §10).

---

## 6. Livrables

| Livrable | Format | Emplacement | Statut |
|---|---|---|---|
| Notebook exécutable | `.ipynb` | `conveyor-rl-optimization_v1/projet_convoyeur_rl.ipynb` | Existe (v1) |
| Configuration de la grille | JSON | `conveyor-rl-optimization_v1/config/config_grille.json` | Existe (v1) |
| Journal de transitions | CSV | `conveyor-rl-optimization_v1/resultats/journal_transitions.csv` | Existe (v1) |
| Courbe d'apprentissage | PNG | `conveyor-rl-optimization_v1/resultats/courbe_apprentissage.png` | Existe (v1) |
| Bilan / rapport court | Markdown / PDF | `docs/08-report-and-defense.md` + rapport final | À rédiger |
| Démonstration orale | Soutenance | — | À préparer |
| Documentation de conception | Markdown | `docs/`, `adr/`, `plan.md`, `tasks.md` | Existe |
| Diagrammes (SVG + HTML interactif) | SVG / HTML | `docs/diagrammes/` | Existe |
| Cahier des charges | Markdown | `docs/cahier-des-charges.md` | Brouillon (ce document) |

---

## 7. Critères d'évaluation (barème)

Le classeur de l'énoncé liste les critères suivants, sur un total de 20 :

| # | Critère | Preuve attendue | Statut |
|---|---|---|---|
| 1 | Modélisation des états, des actions et des récompenses | `docs/03-problem-formalization.md`, config, tests | Fait (v1) |
| 2 | Environnement Gymnasium et règle spécifique | Notebook §3–4, tests de transition | Fait (v1) |
| 3 | Entraînement Q-learning et exploration | Notebook §5, `docs/05-learning-agent.md` | Fait (v1) |
| 4 | Évaluation, comparaison et interprétation | Notebook §6, `docs/06-experimental-protocol.md`, rapport | Fait (v1) |
| 5 | Contrôles et journal des transitions | Notebook §7, CSV contrôlé | Fait (v1) |
| 6 | Démonstration et explications | `docs/08-report-and-defense.md`, soutenance | À faire |
| | **Total /20** | Pondérations : **[À compléter]** | |

---

## 8. Planning prévisionnel

| Phase | Contenu | Échéance | Statut |
|---|---|---|---|
| P0 — Vérification de l'énoncé | Résoudre les questions ouvertes, transcrire les valeurs | [À compléter] | En cours |
| P1 — Gel de la spécification | MDP, grille, récompenses, contrats, ADR | [À compléter] | En cours |
| P2 — Environnement | Implémentation + tests (Porte A) | [À compléter] | Fait (v1) — à valider |
| P3 — Agent Q-learning | Implémentation + tests (Porte B) | [À compléter] | Fait (v1) — à valider |
| P4 — Expériences | Runs, évaluation, CSV, courbe, analyse (Porte C) | [À compléter] | Fait (v1) — à valider |
| P5 — Rapport et soutenance | Rapport, démonstration, réponses (Porte D) | [À compléter] | À faire |
| P6 — Relecture et rendu | Vérification finale et dépôt | [À compléter] | À faire |

Détail opérationnel : `plan.md` et `tasks.md`.

---

## 9. Suivi et gouvernance

- **Questions ouvertes** : `docs/open-questions.md` (`OQ-01` à `OQ-15`).
- **Traçabilité** : `docs/traceability-matrix.md`.
- **Décisions d'architecture** : `adr/ADR-001` à `ADR-005`.
- **Plan et tâches** : `plan.md`, `tasks.md`.
- **Diagrammes** : `docs/diagrammes/README.md` (sources Archify, SVG et HTML interactif).
- **Points de revue avec l'enseignant** : [À compléter — fréquence, format, canal].

---

## 10. Éléments à compléter

- [ ] Identité de l'étudiant, de l'enseignant et de l'établissement.
- [ ] Dates de rendu et de soutenance.
- [ ] Pondération détaillée du barème sur 20.
- [ ] Condition d'échec éventuelle déclenchant la pénalité `−20`.
- [ ] Confirmation des valeurs reprises du classeur : coordonnées, récompenses, limite de 50 pas, décroissance d'ε, 100 épisodes d'évaluation, graines.
- [ ] Format et longueur attendus du rapport.
- [ ] Modalités de la démonstration orale.
- [ ] Décision sur l'extension « ré-entraînement sur la variante ».
- [ ] Politique de diffusion / licence du dépôt.

---

## 11. Annexes

### A. Grille

```text
        c0   c1   c2   c3   c4
r0       .    .    .    .   S1
r1       .    .    .    .    .
r2       .    .    #    .    .
r3       D    #   S0    #    .
r4       A    .    B    .    .
```

### B. Paramètres clés

| Paramètre | Valeur |
|---|---|
| Taille de grille | 5 × 5 |
| États encodés | 75 |
| Actions | 4 |
| Compteur | `0..2`, initial `0` |
| Reset après transfert | `2` (référence) / `1` (variante) |
| Récompenses | `−1`, `−3`, `+20`, `−20` |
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
