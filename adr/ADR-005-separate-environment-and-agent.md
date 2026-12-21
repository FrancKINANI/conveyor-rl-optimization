# ADR-005 : Séparer la dynamique de l'environnement de l'agent apprenant

- **Statut :** Accepté
- **Date :** 2026-12-21

## Contexte

L'environnement définit ce qui se passe physiquement après une action. L'agent définit comment les actions sont sélectionnées et comment les valeurs Q sont mises à jour. Mélanger ces responsabilités rend le débogage et la validation scientifique difficiles.

## Décision

Implémenter l'environnement grille/convoyeur comme un composant indépendant. Garder le Q-learning, les politiques, l'entraînement, l'évaluation et la journalisation dans des modules séparés.

## Conséquences

- Les règles de l'environnement peuvent être testées sans entraînement.
- Plusieurs agents peuvent utiliser le même environnement.
- La baseline aléatoire et l'agent Q-learning peuvent être comparés équitablement.
- Les bugs de transition peuvent être isolés des bugs d'apprentissage.
