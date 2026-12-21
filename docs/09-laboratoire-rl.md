# 9. Laboratoire RL interactif — conception cible (extension future)

> **Statut : conception envisagée, non implémentée.** Ce document décrit le laboratoire RL prévu **après le rendu du projet principal**. Il ne modifie ni le périmètre, ni les livrables, ni le prototype `conveyor-rl-optimization_v1/`. La pile technique (React, FastAPI, persistance) est une orientation proposée, à valider avant développement (voir `adr/ADR-006` et `adr/ADR-007`).

## 9.1 Vision et positionnement

Le prototype v1 répond aux exigences de l'énoncé dans un notebook unique. Le **laboratoire RL** est une extension pédagogique et exploratoire : il transforme ce prototype en une application interactive permettant de modifier l'environnement, de lancer des entraînements paramétrables, de comparer des runs et de rejouer les politiques apprises.

Principes directeurs :

1. **Une seule source de vérité pour les règles** : le moteur RL (environnement, Q-learning, évaluation, BFS) vit côté backend Python ; l'interface ne recalcule jamais les transitions ni les mises à jour Q.
2. **Compatibilité avec la sémantique validée** : les règles de transition, les récompenses additives (`−1`, `−3`, `+20`, `−20`) et la distinction `terminated` / `truncated` restent identiques à celles du sujet et de `docs/03`–`docs/04`.
3. **Reproductibilité** : chaque run conserve un instantané de la configuration, des paramètres d'entraînement, des graines et de la version du moteur.
4. **Extension séparée** : le laboratoire ne remplace pas les livrables du projet ; le prototype v1 reste la référence du rendu.

## 9.2 Fonctionnalités cibles

Les quatre blocs fonctionnels envisagés sont les suivants.

### 9.2.1 Configuration de l'environnement

- Modifier les paramètres : dimensions de la grille (5×5 par défaut), murs, `A`, `B`, dépôt, positions de départ, compteur (`max`, `initial`), valeur de reset (`2` ou `1`), récompenses et limite d'épisode.
- Visualiser **immédiatement** la grille mise à jour (rendu canvas/SVG en direct).
- Valider la configuration en continu : coordonnées dans les bornes, murs uniques, absence de chevauchement entre cases spéciales et murs, au moins un départ valide.
- **Valider chaque nouvelle grille avant tout entraînement** : BFS sur le moteur RL partagé pour vérifier que chaque départ atteint `D`, calculer la distance minimale, contrôler la plage 6–16 pas en mode sujet strict et la solubilité sous `reset = 1` (méthodologie de référence : `docs/04-environment-specification.md` §4.2).
- Signaler les avertissements utiles : départ insoluble, dépôt inatteignable, taille de la table Q recalculée (`n_positions × (max_compteur + 1) × 4`).
- Proposer un **préréglage sujet** (carte 5×5, paramètres de l'énoncé) et une réinitialisation.

### 9.2.2 Entraînement

- Lancer un entraînement avec les paramètres choisis : `alpha`, `gamma`, mode d'exploration (`epsilon` fixe ou décroissant, bornes), nombre d'épisodes, graines aléatoires, nombre d'épisodes d'évaluation et graines d'évaluation.
- Lancer un ou plusieurs runs (par exemple les deux stratégies d'exploration sur plusieurs graines) et suivre leur progression.
- Permettre l'annulation d'un run en cours et afficher un état clair (`en attente`, `en cours`, `terminé`, `échoué`, `annulé`).
- Conserver les tables Q, les politiques gloutonnes, les courbes d'apprentissage et les métriques d'évaluation.

### 9.2.3 Analyse des résultats

- Consulter l'historique des entraînements précédents (liste, filtres, date, configuration, graines).
- Afficher les courbes d'apprentissage (taux de réussite, récompense, moyenne mobile).
- Afficher les métriques d'évaluation : taux de réussite, récompense cumulée moyenne, nombre moyen de pas parmi les réussites, par graine et agrégées.
- Comparer plusieurs runs ou scénarios (grille initiale vs variante) et recharger un run sans le ré-entraîner.

### 9.2.4 Visualisation de la politique

- Afficher sur la grille la politique gloutonne apprise (flèches ou carte de valeurs Q pour un compteur donné ; distinguer les états non visités).
- Observer le déplacement de l'agent pas à pas, avec le compteur courant et les événements (blocage, transfert `A → B`, réussite, troncature).
- Rejouer une trajectoire : lecture/pause, avance pas à pas, vitesse réglable, choix du départ et de la graine d'évaluation.
- Superposer éventuellement le chemin optimal BFS ou la distance restante pour comparer politique apprise et optimalité.

## 9.3 Exigences du laboratoire

Les identifiants `LAB-FR-xx` et `LAB-NFR-xx` sont distincts de ceux du projet principal (`FR-xx`, `NFR-xx`).

### 9.3.1 Exigences fonctionnelles

| ID | Exigence |
|---|---|
| LAB-FR-01 | Permettre l'édition de la configuration de l'environnement (grille, murs, `A`, `B`, dépôt, départs, compteur, reset, récompenses, limite d'épisode). |
| LAB-FR-02 | Afficher la grille mise à jour immédiatement après chaque modification. |
| LAB-FR-03 | Valider la configuration côté serveur et afficher les erreurs en français ; avertir si un départ est insoluble ou si le dépôt est inatteignable. |
| LAB-FR-04 | Fournir un préréglage « sujet » reproduisant la configuration de référence et une action de réinitialisation. |
| LAB-FR-05 | Lancer un entraînement paramétrable : `alpha`, `gamma`, `epsilon`, nombre d'épisodes, graines d'entraînement, protocole d'évaluation et graines d'évaluation. |
| LAB-FR-06 | Exécuter un ou plusieurs runs et exposer leur statut et leur progression ; permettre l'annulation. |
| LAB-FR-07 | Persister chaque run : configuration, hyperparamètres, graines, courbes, métriques, table Q, politique et journal de transitions. |
| LAB-FR-08 | Lister, filtrer, recharger et comparer les runs passés sans ré-entraînement. |
| LAB-FR-09 | Afficher les courbes d'apprentissage et les métriques d'évaluation par graine et agrégées. |
| LAB-FR-10 | Afficher la politique gloutonne sur la grille pour un compteur donné (flèches ou valeurs Q, états non visités distingués). |
| LAB-FR-11 | Rejouer une trajectoire pas à pas (lecture, pause, vitesse, choix du départ et de la graine) avec compteur et événements visibles. |
| LAB-FR-12 | Exporter les données utiles (configuration JSON, journal CSV, métriques) dans un format compatible avec les livrables du projet. |

### 9.3.2 Exigences non fonctionnelles

| ID | Exigence |
|---|---|
| LAB-NFR-01 | Le laboratoire est isolé du prototype v1 : aucune régression des livrables de l'énoncé. |
| LAB-NFR-02 | Le moteur RL est unique et exécuté côté backend ; le frontend n'implémente pas les règles de transition ni le Q-learning. |
| LAB-NFR-03 | Toute entrée est validée côté serveur ; aucun code fourni par l'utilisateur n'est exécuté ; tailles de grille et nombre d'épisodes sont bornés. |
| LAB-NFR-04 | Les runs sont reproductibles : version du moteur, configuration complète et graines sont enregistrées. |
| LAB-NFR-05 | La grille réagit en moins de 100 ms ; un entraînement long ne bloque pas l'interface (exécution asynchrone). |
| LAB-NFR-06 | Le moteur reste testable par fonctions pures (tests unitaires, non-régression sur les cas T1–T9, tests de contrat API, tests E2E frontend). |
| LAB-NFR-07 | Les erreurs API sont structurées et lisibles ; les messages affichés sont en français. |
| LAB-NFR-08 | Le déploiement local reste simple ; CORS et accès restreints par défaut ; aucune dépendance à un service externe obligatoire. |
| LAB-NFR-09 | L'interface est utilisable sur desktop et tablette (mise en page responsive, contrastes suffisants). |
| LAB-NFR-10 | Les décisions de persistance et de files d'exécution sont documentées et réversibles sans casser l'historique. |

## 9.4 Architecture cible

```text
┌─────────────────────────────────────────────┐
│  Frontend React (Vite + TypeScript)         │
│  Configuration · Entraînement · Analyse ·   │
│  Politique et rejeu                         │
└──────────────────┬──────────────────────────┘
                   │ HTTP / JSON  (/api/v1)
┌──────────────────▼──────────────────────────┐
│  Backend FastAPI (Python)                   │
│  Validation Pydantic · REST · jobs          │
└──────────────────┬──────────────────────────┘
                   │ appels Python
┌──────────────────▼──────────────────────────┐
│  Moteur RL Python                           │
│  transition · ConveyorGridEnv · Q-learning  │
│  évaluation · BFS · sérialisation           │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│  Persistance                                │
│  métadonnées (SQLite) · artéfacts (JSON/NPZ)│
└─────────────────────────────────────────────┘
```

**Rôles des couches :**

- **Frontend React** : quatre vues principales (éditeur de configuration, lanceur d'entraînement, analyse/historique, visualisation de politique et rejeu). Il gère l'état d'affichage et appelle l'API ; aucun calcul de transition ou de Q-learning.
- **Backend FastAPI** : expose une API REST versionnée `/api/v1`, valide les requêtes, orchestre les runs et sert les métriques, politiques et trajectoires. Documentation OpenAPI générée.
- **Moteur RL Python** : encapsule les règles validées du sujet. À terme, il doit être extrait du notebook v1 (ou réimplémenté puis vérifié contre les vecteurs de référence T1–T9) pour éviter deux implémentations divergentes.
- **Persistance** : métadonnées de runs dans une base légère (SQLite proposé) et artéfacts volumineux (tables Q, journaux, trajectoires) dans des fichiers versionnés par run. Le détail est proposé dans `adr/ADR-007` et reste à valider.

**Style d'échange (indicatif, non figé) :**

| Méthode | Route indicative | Rôle |
|---|---|---|
| `POST` | `/api/v1/config/validate` | Valider une configuration et renvoyer erreurs/avertissements |
| `POST` | `/api/v1/runs` | Créer et lancer un ou plusieurs runs |
| `GET` | `/api/v1/runs` | Lister l'historique |
| `GET` | `/api/v1/runs/{id}` | Détail et statut d'un run |
| `GET` | `/api/v1/runs/{id}/metrics` | Courbes et métriques d'évaluation |
| `GET` | `/api/v1/runs/{id}/policy` | Politique gloutonne (ou valeurs Q) |
| `GET` | `/api/v1/runs/{id}/trajectory` | Trajectoire rejouable pour un départ/une graine |
| `DELETE` | `/api/v1/runs/{id}` | Supprimer un run |

La progression temps réel pourra utiliser du polling ou des événements serveur (SSE) ; le choix est laissé ouvert (`OQ-21`).

## 9.5 Modèle de données indicatif

| Entité | Champs principaux |
|---|---|
| `Config` | dimensions, murs, `A`, `B`, dépôt, départs, compteur, reset, récompenses, limite d'épisode |
| `Run` | `id`, date, nom, `config` (instantané), `algo_config` (`alpha`, `gamma`, `epsilon`, épisodes, graines), statut, version moteur |
| `TrainingMetrics` | réussite et récompense par épisode, courbes lissées, longueur, epsilon par épisode |
| `Evaluation` | scénario, politique, graine d'entraînement, graine d'évaluation, départ, réussite, retour, nombre de pas |
| `Policy` | table Q ou politique gloutonne dérivée, politique aléatoire éventuelle |
| `Trajectory` | suite d'états, actions, récompenses, compteurs, événements `blocked`/`transferred`, drapeaux finaux |

## 9.6 Sécurité, limites et garde-fous

- Aucune exécution de code Python fourni par l'utilisateur ; seuls des paramètres numériques et des coordonnées sont acceptés.
- Bornes explicites sur les dimensions de grille, le nombre de murs, le compteur maximal, le nombre d'épisodes, le nombre de runs simultanés et la taille des artéfacts.
- Validation systématique côté backend, même si le frontend valide déjà pour l'ergonomie.
- Accès local par défaut ; toute exposition réseau ou multi-utilisateur nécessiterait une décision d'architecture supplémentaire (`OQ-22`).

## 9.7 Découpage prévisionnel (phase P7, après rendu)

| Étape | Contenu | Critère de sortie |
|---|---|---|
| L0 — Cadrage | Valider ce document, `ADR-006`, `ADR-007` et les questions `OQ-19` à `OQ-23` | Périmètre et pile validés |
| L1 — Moteur partagé | Extraire/encapsuler le moteur RL Python et ses tests (T1–T9 + tests unitaires) | Moteur importable, non-régression prouvée |
| L2 — Backend | API FastAPI de configuration, validation, runs, métriques, politique, trajectoire | Contrats OpenAPI testés |
| L3 — Exécution et persistance | Jobs asynchrones, statuts, annulation, stockage des runs et artéfacts | Run relançable et historique durable |
| L4 — Frontend configuration | Éditeur de grille et paramètres avec rendu immédiat | Validation et avertissements visibles |
| L5 — Frontend entraînement et analyse | Lanceur, progression, historique, courbes, métriques | Runs comparables dans l'interface |
| L6 — Frontend politique et rejeu | Politique gloutonne, rejeu pas à pas, événements | Trajectoire rejouée fidèlement au backend |
| L7 — Recette | Tests E2E, documentation de lancement, revue sécurité/performance | Critères d'acceptation ci-dessous satisfaits |

## 9.8 Critères d'acceptation du laboratoire

1. Les quatre blocs (configuration, entraînement, analyse, visualisation) sont utilisables sans ligne de commande.
2. Une configuration modifiée est validée côté serveur et la grille se met à jour immédiatement.
3. Un run peut être lancé, suivi, annulé si nécessaire, puis retrouvé après rechargement de l'application.
4. Les résultats d'évaluation du laboratoire sur la configuration « sujet » reproduisent ceux du moteur de référence à graines égales.
5. Le rejeu d'une trajectoire correspond exactement aux transitions et récompenses du moteur backend.
6. Les tests unitaires, de contrat API et E2E passent ; le prototype v1 reste intact.

## 9.9 Points à trancher avant développement

- `OQ-19` : grille fixe 5×5 ou dimensions configurables dans le laboratoire.
- `OQ-20` : solution de persistance (SQLite + fichiers proposée dans `adr/ADR-007`).
- `OQ-21` : progression des runs par polling ou SSE.
- `OQ-22` : déploiement local uniquement ou accès multi-utilisateur.
- `OQ-23` : mode « sujet strict » (contraintes 6–16 pas, récompenses imposées) vs mode libre.
