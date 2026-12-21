# ADR-007 : Exécuter et persister les runs du laboratoire côté backend

- **Statut :** Proposé — non implémenté ; décision à confirmer avant développement du laboratoire
- **Date :** 2026-12-21

## Contexte

Le laboratoire RL doit conserver l'historique des entraînements, tracer les courbes, comparer des runs, afficher les politiques et rejouer des trajectoires sans ré-entraîner. Chaque run doit rester reproductible et auditable : configuration complète, hyperparamètres, graines, version du moteur, métriques et table Q.

Un stockage dans le navigateur (`localStorage`) est insuffisant : capacité limitée, tables Q volumineuses, pas de partage entre clients, risque de perte et absence de garantie d'intégrité. Il faut donc définir où et comment les runs sont exécutés et conservés.

## Décision

Placer l'exécution et la persistance des runs **côté backend Python** :

- Chaque demande de run crée un identifiant unique et un **instantané immuable** de la configuration, des paramètres d'algorithme et des graines.
- Un cycle de vie explicite est associé à chaque run : `en attente`, `en cours`, `terminé`, `échoué`, `annulé`.
- Les métadonnées et l'index de l'historique sont stockés dans une base légère (SQLite proposée) ; les artéfacts volumineux (table Q, politique, journal de transitions, trajectoires, résultats d'évaluation) sont stockés dans des fichiers dédiés au run.
- Aucune exécution de code utilisateur : seuls des paramètres validés sont acceptés ; des bornes limitent dimensions, épisodes, runs simultanés et taille des artéfacts.
- Les formats de fichiers et le schéma de base sont à figer en phase L0/L3 ; toute évolution devra préserver la lecture des runs existants ou prévoir une migration.

## Conséquences

Positives :
- Historique durable, consultable et rejouable sans ré-entraînement.
- Reproductibilité et audit facilités par l'instantané de configuration et la version du moteur.
- Le frontend reste léger : il ne manipule que des résumés et des séries demandées à l'API.
- Possibilité d'exporter les artéfacts dans des formats compatibles avec les livrables du projet (JSON, CSV).

Compromis et coûts :
- Gestion de la concurrence, de l'annulation et du nettoyage des artéfacts à prévoir.
- Sauvegarde et migration de la base et des fichiers nécessaires.
- Limites de stockage à définir (rétention des runs, purge manuelle).

## Alternatives écartées pour la cible

- **Stockage navigateur uniquement** : capacité et fiabilité insuffisantes pour les tables Q et l'historique.
- **Fichiers JSON uniquement** : simple, mais l'indexation, le filtrage et la concurrence deviennent fragiles dès que l'historique grandit.
- **Base externe lourde (PostgreSQL, etc.)** : surdimensionnée pour un laboratoire local mono-utilisateur à ce stade.
