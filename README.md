# Optimisation RL d'un convoyeur

**Titre de travail :** Apprentissage par renforcement pour le routage sur convoyeur à transfert différé
**Dépôt suggéré :** `conveyor-rl-optimization`

Une étude de reinforcement learning tabulaire dans laquelle un robot évolue dans un gridworld et doit atteindre un dépôt en tenant compte d'un mécanisme de transfert par convoyeur doté d'un compteur de temporisation.

> **Statut de la documentation :** base d'ingénierie initiale. Les exigences mémorisées à partir de l'énoncé et les décisions discutées avec l'étudiant sont consignées séparément des hypothèses qui restent à vérifier dans le classeur Excel d'origine. Ne pas traiter les hypothèses non résolues comme des règles d'implémentation définitives.

## Objectifs du projet

1. Construire un environnement déterministe et testable qui représente fidèlement l'énoncé.
2. Implémenter le Q-learning tabulaire avec les calendriers d'exploration demandés.
3. Comparer les agents appris à une baseline aléatoire.
4. Comparer les deux variantes de temporisation du convoyeur.
5. Rendre les expériences reproductibles et les conclusions fondées sur des preuves.
6. Produire une implémentation et un rapport que l'étudiant peut expliquer et défendre.

## Carte de la documentation

- `docs/01-project-charter.md` — objectif, périmètre, parties prenantes et critères de réussite.
- `docs/02-requirements.md` — exigences fonctionnelles et non fonctionnelles.
- `docs/03-problem-formalization.md` — MDP, états, actions, transitions et récompense.
- `docs/04-environment-specification.md` — grille et contrat `reset`/`step`.
- `docs/05-learning-agent.md` — Q-learning, politique et hyperparamètres.
- `docs/06-experimental-protocol.md` — graines, entraînement, évaluation et métriques.
- `docs/07-validation-plan.md` — tests et portes d'acceptation.
- `docs/08-report-and-defense.md` — structure du rapport et préparation à la soutenance.
- `docs/open-questions.md` — décisions à vérifier avant l'implémentation.
- `adr/` — comptes rendus de décisions d'architecture (ADR).

## État actuel du projet

**Phase :** exigences et conception du système.
**État de l'implémentation :** non commencée / non validée.
**Coordonnées de la grille :** volontairement non fixées pour l'instant.
**Source de vérité :** le classeur d'énoncé original du professeur. Le revérifier avant de figer toute règle.

## Installation suggérée

L'implémentation envisagée utilise Python 3 avec NumPy, Gymnasium (ou un petit environnement personnalisé compatible Gymnasium) et Matplotlib. Les versions exactes des dépendances devront être épinglées une fois l'environnement Python local inspecté.
