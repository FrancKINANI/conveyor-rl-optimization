# Diagrammes du projet

Les schémas et diagrammes sont produits avec **Archify** (profil de qualité `showcase`), à partir de la spécification (`docs/03`, `docs/04`, `docs/06`) et de la configuration décrite dans `docs/04` §4.3. Chaque diagramme existe en deux formats :

- **SVG** : version statique, thème clair, intégrée aux documents Markdown du dépôt ;
- **HTML** : version interactive (zoom, thème clair/sombre, navigation entre nœuds, sources).

## Inventaire

| Diagramme | Type Archify | Contenu | Fichiers |
|---|---|---|---|
| Architecture du système | `architecture` | Configuration JSON, harnais expérimental, agent Q-learning, environnement Gymnasium et artefacts | [SVG](architecture-systeme-rl.svg) · [HTML](architecture-systeme-rl.html) |
| Règle de transition d'un pas (`step`) | `workflow` | Ordre des tests (blocage, transfert `A → B`, déplacement), récompenses additives et issues de fin d'épisode | [SVG](workflow-regle-transition.svg) · [HTML](workflow-regle-transition.html) |
| Pipeline expérimental | `dataflow` | Configuration → entraînement → politiques → évaluation → métriques, journal CSV et courbe ; la variante réévalue sans réentraîner | [SVG](dataflow-pipeline-experimental.svg) · [HTML](dataflow-pipeline-experimental.html) |
| Cycle de vie d'un épisode | `lifecycle` | `reset`, pas en cours, réussite (`terminated`), troncature (`truncated`) et effet réel de la variante | [SVG](lifecycle-episode.svg) · [HTML](lifecycle-episode.html) |

## Sources et vérification

Les candidats Archify (`.archify/`) sont des sources de travail **locales et non versionnées** ; ils déclarent leurs sources sur les documents de spécification du dépôt (`docs/03-problem-formalization.md`, `docs/04-environment-specification.md`, `docs/06-experimental-protocol.md`).

Les contrôles automatisés Archify (`validate`, `deliver`, `check`, `browser-check`) passent pour les quatre diagrammes. Les SVG exportés (thème clair) ont été contrôlés visuellement : lisibilité des libellés, sens des flèches et absence de troncature.

## Régénération

Les candidats étant locaux, la régénération suppose de disposer d'Archify et des dossiers `.archify/<type>-<slug>-<horodatage>/candidate.json`. Depuis la racine du dépôt, avec Chrome ou Chromium accessible :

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

Remplacer le type, le dossier `.archify/...` et le nom du fichier pour les autres diagrammes. Réépingler les candidats sur la révision courante si la spécification change.
