# 2. Spécification des exigences

> **Note.** Ce document détaille les exigences de référence. Les règles marquées **ÉNONCÉ** sont transcrites du classeur `docs/sujet/subject.xlsx` (feuille `Sheet1`) ; les points marqués **CHOIX DE CONCEPTION** sont des décisions de conception du projet, non imposées par le classeur, et restent suivis dans `docs/open-questions.md`. Les valeurs effectivement imposées sont distinguées des choix de conception.

## 2.1 Étiquettes des exigences

- **ÉNONCÉ** : règle transcrite du classeur `subject.xlsx`.
- **CHOIX DE CONCEPTION** : décision explicite du projet, documentée et testable.
- **À CONFIRMER** : point non spécifié par le classeur, à valider avec l'enseignant (`OQ-xx`).

## 2.2 Exigences fonctionnelles

| ID | Exigence | Source / statut |
|---|---|---|
| FR-01 | Représenter une grille 5 × 5. | ÉNONCÉ (`H7`) |
| FR-02 | Placer exactement trois cases de mur uniques. | ÉNONCÉ (`H7`) ; coordonnées CHOIX DE CONCEPTION |
| FR-03 | Prendre en charge deux cases de départ possibles, chacune permettant une réussite en 6 à 16 pas. | ÉNONCÉ (`H7`) ; coordonnées CHOIX DE CONCEPTION |
| FR-04 | Représenter la case d'entrée du convoyeur `A`, la sortie `B` et le dépôt `D`. | ÉNONCÉ (`H7`, `D2`) ; coordonnées CHOIX DE CONCEPTION |
| FR-05 | Exposer quatre actions cardinales : nord, sud, est, ouest, toujours sélectionnables (aucun masquage des actions bloquées). | ÉNONCÉ (`H7`, `H9`, `H10`) |
| FR-06 | Représenter l'état par `(x, y, c)` (`x` ligne, `y` colonne, `c` compteur) encodé en entier : `position = x × 5 + y`, `etat = position × 3 + compteur`, 75 valeurs (`0..74`) ; table Q directe `75 × 4`. | ÉNONCÉ (`C2`, `H8`) ; coordonnées et encodage/table CHOIX DE CONCEPTION |
| FR-07 | Entrer sur `A` avec un compteur `0` transfère immédiatement en `B` et recharge le compteur à `2` en référence (la variante recharge à `1`). | ÉNONCÉ (`D2`, `E2`, `F2`) |
| FR-08 | Décrémenter le compteur (plancher `0`) à chaque pas sans transfert, y compris un pas bloqué. | ÉNONCÉ (`D2`, `H10`) |
| FR-09 | Entrer sur `A` avec un compteur strictement positif ne transfère pas et laisse l'agent sur `A`. | ÉNONCÉ (`E2`, `D2`) |
| FR-10 | Exposer l'API Gymnasium : `reset(seed, options)` renvoie `(etat, info)` ; `step(action)` renvoie un 5-uplet. | ÉNONCÉ (`H11`) |
| FR-11 | Action bloquée (mur ou bord) : position inchangée, compteur décrémenté, un pas consommé, récompense effective `−4`. | ÉNONCÉ (`H10`, `H9`) |
| FR-12 | Récompense additive : composantes `−1` par action, `−3` si bloqué, `+20` si réussite, `−20` si échec défini par le sujet ; valeurs effectives `−1` (normal), `−4` (bloqué), `+19` (réussite) ; aucune condition d'échec n'est définie, donc `−20` n'est jamais déclenché (`OQ-17`). | ÉNONCÉ (`H9`) ; non-invention d'une condition d'échec CHOIX DE CONCEPTION ; centralisation en configuration CHOIX DE CONCEPTION |
| FR-13 | Fin d'épisode : réussite → `terminated = True` ; 50 actions sans réussite → `truncated = True` ; réussite au 50ᵉ pas → `terminated = True`, `truncated = False`. | ÉNONCÉ (`H10`) |
| FR-14 | Q-learning tabulaire `(75 × 4)` initialisé à zéro, `alpha = 0,10`, `gamma = 0,95`, 1 500 épisodes par run, graines d'entraînement `11`, `22`, `33`. | ÉNONCÉ (`H14`), initialisation à zéro CHOIX DE CONCEPTION |
| FR-15 | Exploration : ε fixe `0,20` et ε décroissant linéairement de `1,00` (premier épisode) à `0,05` (dernier épisode) ; départage aléatoire uniforme des égalités entre toutes les actions maximales, en entraînement comme en évaluation. | Bornes/valeurs ÉNONCÉ (`H14`) ; interpolation linéaire et départage CHOIX DE CONCEPTION |
| FR-16 | Mise à jour Q : pas de bootstrap si `terminated`, bootstrap conservé si `truncated`. | ÉNONCÉ (`H14`) |
| FR-17 | Évaluation : tables Q figées, politiques gloutonnes (`ε = 0`) comparées à un agent aléatoire sur 100 épisodes par politique, par scénario et par graine d'entraînement, graines `101–200`, mêmes départs, flux d'actions séparés. | ÉNONCÉ (`H15`) |
| FR-18 | Variante : seul le reset après transfert passe de `2` à `1` ; les trois politiques figées sont réévaluées avec le même protocole ; une solution reste possible. | ÉNONCÉ (`H16`, `F2`) |
| FR-19 | Métriques : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites ; courbe d'apprentissage et tableau par scénario. | ÉNONCÉ (`H17`) |
| FR-20 | Journal CSV : `run, episode, pas, etat, action, recompense, etat_suivant, termine, tronque` ; contrôles de plages, champs manquants, unicité de `(run, episode, pas)`, continuité et rejeu. | ÉNONCÉ (`H20`) |
| FR-21 | Livrer notebook exécutable, configuration JSON, CSV d'exemple, courbe, bilan court, dépendances et commande d'exécution. | ÉNONCÉ (`H21`) |
| FR-22 | Démonstration : rejouer une trajectoire, expliquer une mise à jour Q, comparer le comportement sur la grille initiale et sur la variante. | ÉNONCÉ (`H22`) |

## 2.3 Détail des récompenses (convention additive)

L'énoncé (`H9`) énonce des **suppléments** additifs, pas des récompenses totales :

```text
r = r_pas + 1[bloqué] × r_bloque + 1[dépôt atteint] × r_reussite + 1[échec du sujet] × r_echec
```

| Composante | Clé de configuration | Valeur | Source |
|---|---|---:|---|
| Coût par action | `recompenses.pas` | `−1` | ÉNONCÉ (`H9`) |
| Supplément déplacement bloqué | `recompenses.bloque` | `−3` | ÉNONCÉ (`H9`) |
| Supplément réussite | `recompenses.reussite` | `+20` | ÉNONCÉ (`H9`) |
| Supplément échec défini par le sujet | `recompenses.echec` | `−20` | ÉNONCÉ (`H9`) — aucune condition d'échec définie pour ce sujet |

Valeurs effectives : `−1` pour un pas normal, `−1 + (−3) = −4` pour un pas bloqué, `−1 + 20 = +19` pour le pas terminal de réussite. La composante `−20` reste dans la configuration mais n'est jamais déclenchée : aucune condition d'échec n'est définie pour ce thème et il a été décidé de ne pas en inventer (`OQ-17` résolu, `docs/10` `D-10`). La troncature à 50 pas reste une fin externe sans pénalité `−20`.

L'implémentation doit centraliser les valeurs dans `config/config_grille.json` avec une convention additive explicite, plutôt que de disperser des littéraux dans le code.

## 2.4 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| NFR-01 | Transitions d'environnement déterministes pour un état et une action fixés (aucune stochasticité décrite par l'énoncé). |
| NFR-02 | Génération de nombres aléatoires reproductible à l'aide de graines explicites et de flux séparés par usage. |
| NFR-03 | La logique de l'environnement doit être indépendante de la logique de Q-learning. |
| NFR-04 | Les règles de transition doivent être testées unitairement avant l'entraînement. |
| NFR-05 | L'entraînement et l'évaluation doivent être des procédures séparées. |
| NFR-06 | L'évaluation d'une politique apprise utilise une sélection gloutonne (`ε = 0`), avec tirage uniforme parmi les actions maximales en cas d'égalité et un flux aléatoire d'actions dédié ; les tables Q sont figées. |
| NFR-07 | Chaque expérience doit enregistrer la configuration, la graine et les métriques. |
| NFR-08 | Le code et la documentation distinguent la terminaison (`terminated`) de la troncature (`truncated`). |
| NFR-09 | Les coordonnées de la grille et les paramètres doivent être configurables plutôt que codés en dur dans plusieurs modules. |
| NFR-10 | Les conclusions doivent être étayées par des résultats mesurés, reproductibles et rejoués à partir de la configuration enregistrée. |

## 2.5 Liste de contrôle des livrables

- [x] Implémentation Python / notebook exécutable (`src/conveyor_rl/`, `notebooks/projet_convoyeur_rl.ipynb` exécuté par `nbconvert`).
- [x] Configuration explicite de la grille — `config/config_grille.json`.
- [x] Implémentation et contrôles de l'environnement — tests T1–T9 et `check_env` (Porte A franchie).
- [x] Implémentation du Q-learning — `train_q` (Porte B franchie).
- [x] Agents à epsilon fixe et à epsilon décroissant.
- [x] Baseline aléatoire.
- [x] Journal CSV des expériences — `results/logs/journal_transitions.csv` validé (1 676 transitions).
- [x] Courbe d'apprentissage — `results/figures/courbe_apprentissage.png`.
- [x] Résultats comparatifs pour la grille initiale et la variante — `results/tables/`.
- [x] Analyse écrite et rapport final — `rapport.md`.
- [x] Exemple de trajectoire — `scripts/demo.py`, `results/tables/trajectoire_echec_variante.md`.
- [x] Mise à jour Q calculée à la main — `scripts/demo.py`, `tests/test_agent.py`.
- [x] Explication orale des décisions de conception et des limites — fiche `docs/08` §8.4.

## 2.6 Extension future — laboratoire RL interactif

Le laboratoire RL (dashboard React + backend FastAPI : configuration interactive, entraînement paramétrable, analyse des résultats, visualisation et rejeu des politiques) est décrit dans `docs/09-laboratoire-rl.md` avec ses propres exigences `LAB-FR-xx` / `LAB-NFR-xx`. Il constitue une **extension future P7 après le rendu**, ne modifie pas les exigences `FR-xx` / `NFR-xx` ci-dessus et **n'est pas implémenté** dans le projet principal. Les décisions d'architecture `adr/ADR-006` et `adr/ADR-007` sont acceptées pour P7, les questions de cadrage `OQ-19` à `OQ-23` sont tranchées et la clôture P6 est acquise (30 décembre 2026) ; le développement P7.1 peut démarrer.
