# Frontend React du laboratoire (P7.4)

Interface React + TypeScript (Vite) pour les quatre blocs du laboratoire :
configuration de la grille, entraînement paramétrable avec suivi par polling,
historique/analyse, politique et rejeu pas à pas.

## Invariant

Le frontend ne contient aucune règle du convoyeur ni du Q-learning (transition,
récompenses, BFS, terminaison/troncature, évaluation, mise à jour Q). Toutes
les données et tous les calculs viennent de l'API `/api/v1` du backend
FastAPI ; le client HTTP unique est `src/api.ts`. Ce garde-fou est contrôlé par
`tests/test_lab_architecture.py` et par les tests frontend.

## Développement

Lancer d'abord le backend sur `127.0.0.1:8000` (voir `lab/README.md`), puis :

```bash
cd lab/frontend
npm install
npm run dev
```

Vite sert l'interface sur `http://127.0.0.1:5173` et redirige `/api` vers
`http://127.0.0.1:8000` (pas de CORS nécessaire en développement).

## Tests et build

```bash
npm test        # Vitest + Testing Library (jsdom)
npm run build   # vérification TypeScript + bundle de production dans dist/
```

## Organisation

- `src/api.ts` : client HTTP unique (`/api/v1`), erreurs structurées.
- `src/types.ts` : miroir TypeScript des schémas Pydantic.
- `src/views/ConfigView.tsx` : édition de la grille 5×5 et validation serveur.
- `src/views/TrainingView.tsx` : formulaire d'entraînement, création, polling ~1 s, annulation.
- `src/views/HistoryView.tsx` : filtres, détail, courbes, évaluation, exports, suppression.
- `src/views/PolicyView.tsx` : politique gloutonne par compteur et rejeu pas à pas.
- `src/components/` : grille, graphique SVG et liste d'erreurs (affichage passif).
