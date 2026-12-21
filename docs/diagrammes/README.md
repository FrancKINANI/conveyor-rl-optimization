# Diagrammes du projet

Les schémas et diagrammes sont produits avec **Archify** (profil de qualité `showcase`), à partir du notebook et de la configuration du prototype v1. Chaque diagramme existe en deux formats :

- **SVG** : version statique, thème clair, intégrée aux documents Markdown du dépôt ;
- **HTML** : version interactive (zoom, thème clair/sombre, navigation entre nœuds, sources).

## Inventaire

| Diagramme | Type Archify | Contenu | Fichiers |
|---|---|---|---|
| Architecture du système | `architecture` | Configuration JSON, harnais expérimental, agent Q-learning, environnement Gymnasium et artefacts | [SVG](architecture-systeme-rl.svg) · [HTML](architecture-systeme-rl.html) · [source](../../.archify/architecture-architecture-systeme-rl-20261221-221337/candidate.json) |
| Règle de transition d'un pas (`step`) | `workflow` | Ordre des tests (blocage, transfert `A → B`, déplacement), récompenses et issues de fin d'épisode | [SVG](workflow-regle-transition.svg) · [HTML](workflow-regle-transition.html) · [source](../../.archify/workflow-workflow-regle-transition-20261221-221337/candidate.json) |
| Pipeline expérimental | `dataflow` | Configuration → entraînement → politiques → évaluation → métriques, journal CSV et courbe | [SVG](dataflow-pipeline-experimental.svg) · [HTML](dataflow-pipeline-experimental.html) · [source](../../.archify/dataflow-dataflow-pipeline-experimental-20261221-221337/candidate.json) |
| Cycle de vie d'un épisode | `lifecycle` | `reset`, pas en cours, réussite (`terminated`) et troncature (`truncated`) | [SVG](lifecycle-episode.svg) · [HTML](lifecycle-episode.html) · [source](../../.archify/lifecycle-lifecycle-episode-20261221-221337/candidate.json) |

## Sources et vérification

Les candidats Archify déclarent leurs sources sur `conveyor-rl-optimization_v1/projet_convoyeur_rl.ipynb` et `conveyor-rl-optimization_v1/config/config_grille.json`, épinglées sur la révision `1ae17da0655d2efd80b556127a81be77b068575f`.

Les contrôles automatisés Archify (`validate`, `deliver`, `check`, `browser-check`) passent pour les quatre diagrammes. Les SVG exportés (thème clair) ont été contrôlés visuellement : lisibilité des libellés, sens des flèches et absence de troncature.

## Régénération

Depuis la racine du dépôt, avec Chrome ou Chromium accessible :

```bash
export ARCHIFY_CHROME=/chemin/vers/chrome
node <archify>/bin/archify.mjs finalize workflow \
  .archify/workflow-workflow-regle-transition-20261221-221337/candidate.json \
  docs/diagrammes/workflow-regle-transition.html \
  --repo-root . --quality showcase --json
node <archify>/bin/export-svg.mjs \
  docs/diagrammes/workflow-regle-transition.html \
  docs/diagrammes/workflow-regle-transition.svg light
```

Remplacer le type, le dossier `.archify/...` et le nom du fichier pour les autres diagrammes. Les sources doivent être réépinglées sur le nouveau commit si le notebook ou la configuration change.
