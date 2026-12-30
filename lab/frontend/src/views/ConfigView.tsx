import React from "react";

import type {
  ConfigPayload,
  ConfigValidationResponse,
  Mode,
} from "../types";
import { ConfigGrid, type CellTool } from "../components/GridView";
import { ErrorList } from "../components/ErrorList";

interface ConfigViewProps {
  config: ConfigPayload;
  validation: ConfigValidationResponse | null;
  validating: boolean;
  apiErrors: { code: string; champ: string; message: string }[];
  onChange: (config: ConfigPayload) => void;
  onReloadPreset: () => void;
}

const TOOLS: { id: CellTool; label: string }[] = [
  { id: "mur", label: "Mur" },
  { id: "A", label: "Entrée A" },
  { id: "B", label: "Sortie B" },
  { id: "depot", label: "Dépôt D" },
  { id: "depart", label: "Départ" },
  { id: "effacer", label: "Effacer" },
];

function withoutWall(
  walls: [number, number][],
  x: number,
  y: number,
): [number, number][] {
  return walls.filter(([cx, cy]) => !(cx === x && cy === y));
}

export function ConfigView({
  config,
  validation,
  validating,
  apiErrors,
  onChange,
  onReloadPreset,
}: ConfigViewProps) {
  const [tool, setTool] = React.useState<CellTool>("mur");

  function updateGrid(mutator: (grid: ConfigPayload["grille"]) => ConfigPayload["grille"]) {
    onChange({ ...config, grille: mutator(config.grille) });
  }

  function handleCellClick(x: number, y: number) {
    const grid = config.grille;
    const coord: [number, number] = [x, y];
    if (tool === "mur") {
      const exists = grid.murs.some(([cx, cy]) => cx === x && cy === y);
      updateGrid((g) => ({
        ...g,
        murs: exists ? withoutWall(g.murs, x, y) : [...g.murs, coord],
      }));
      return;
    }
    if (tool === "A" || tool === "B" || tool === "depot") {
      updateGrid((g) => ({
        ...g,
        murs: withoutWall(g.murs, x, y),
        [tool]: coord,
      }));
      return;
    }
    if (tool === "depart") {
      const exists = grid.departs.some(([cx, cy]) => cx === x && cy === y);
      updateGrid((g) => ({
        ...g,
        murs: withoutWall(g.murs, x, y),
        departs: exists
          ? g.departs.filter(([cx, cy]) => !(cx === x && cy === y))
          : [...g.departs, coord],
      }));
      return;
    }
    if (tool === "effacer") {
      updateGrid((g) => ({
        ...g,
        murs: withoutWall(g.murs, x, y),
        departs: g.departs.filter(([cx, cy]) => !(cx === x && cy === y)),
      }));
    }
  }

  function setMode(mode: Mode) {
    onChange({ ...config, mode });
  }

  function updateCounter(field: keyof ConfigPayload["compteur"], value: number) {
    onChange({ ...config, compteur: { ...config.compteur, [field]: value } });
  }

  function updateReward(field: "pas" | "bloque" | "reussite" | "echec", value: number) {
    onChange({
      ...config,
      recompenses: { ...config.recompenses, [field]: value },
    });
  }

  return (
    <section className="view">
      <div className="view-header">
        <h2>Configuration de l'environnement</h2>
        <div className="row">
          <label className="inline-field">
            Mode
            <select
              aria-label="Mode de validation"
              value={config.mode}
              onChange={(event) => setMode(event.target.value as Mode)}
            >
              <option value="strict">Sujet strict</option>
              <option value="libre">Libre (hors sujet)</option>
            </select>
          </label>
          <button type="button" onClick={onReloadPreset}>
            Préréglage sujet
          </button>
        </div>
      </div>

      <div className="config-layout">
        <div>
          <div className="toolbar" role="toolbar" aria-label="Outils d'édition">
            {TOOLS.map((item) => (
              <button
                key={item.id}
                type="button"
                className={tool === item.id ? "active" : ""}
                aria-pressed={tool === item.id}
                onClick={() => setTool(item.id)}
              >
                {item.label}
              </button>
            ))}
          </div>
          <ConfigGrid grid={config.grille} tool={tool} onCellClick={handleCellClick} />
          <p className="muted">
            Cliquez sur une case pour appliquer l'outil sélectionné. La grille est fixe 5×5.
          </p>
          <dl className="summary-list">
            <div>
              <dt>Entrée A</dt>
              <dd>
                ({config.grille.A[0]}, {config.grille.A[1]})
              </dd>
            </div>
            <div>
              <dt>Sortie B</dt>
              <dd>
                ({config.grille.B[0]}, {config.grille.B[1]})
              </dd>
            </div>
            <div>
              <dt>Dépôt D</dt>
              <dd>
                ({config.grille.depot[0]}, {config.grille.depot[1]})
              </dd>
            </div>
            <div>
              <dt>Départs</dt>
              <dd>
                {config.grille.departs.map(([x, y], index) => (
                  <span key={`${x}-${y}`} className="tag">
                    S{index} ({x}, {y})
                  </span>
                ))}
              </dd>
            </div>
          </dl>
        </div>

        <div className="panel">
          <h3>Paramètres</h3>
          <fieldset>
            <legend>Compteur</legend>
            <label>
              Max
              <input
                type="number"
                min={1}
                max={10}
                value={config.compteur.max}
                onChange={(event) => updateCounter("max", Number(event.target.value))}
              />
            </label>
            <label>
              Initial
              <input
                type="number"
                value={config.compteur.initial}
                onChange={(event) =>
                  updateCounter("initial", Number(event.target.value))
                }
              />
            </label>
            <label>
              Reset référence
              <input
                type="number"
                value={config.compteur.reset_initial}
                onChange={(event) =>
                  updateCounter("reset_initial", Number(event.target.value))
                }
              />
            </label>
            <label>
              Reset variante
              <input
                type="number"
                value={config.compteur.reset_variante}
                onChange={(event) =>
                  updateCounter("reset_variante", Number(event.target.value))
                }
              />
            </label>
          </fieldset>
          <fieldset>
            <legend>Récompenses additives ({config.recompenses.convention})</legend>
            <label>
              Pas
              <input
                type="number"
                value={config.recompenses.pas}
                onChange={(event) => updateReward("pas", Number(event.target.value))}
              />
            </label>
            <label>
              Blocage
              <input
                type="number"
                value={config.recompenses.bloque}
                onChange={(event) => updateReward("bloque", Number(event.target.value))}
              />
            </label>
            <label>
              Réussite
              <input
                type="number"
                value={config.recompenses.reussite}
                onChange={(event) =>
                  updateReward("reussite", Number(event.target.value))
                }
              />
            </label>
            <label>
              Échec
              <input
                type="number"
                value={config.recompenses.echec}
                onChange={(event) => updateReward("echec", Number(event.target.value))}
              />
            </label>
          </fieldset>
          <fieldset>
            <legend>Épisode</legend>
            <label>
              Limite de pas
              <input
                type="number"
                min={1}
                max={1000}
                value={config.episode.max_pas}
                onChange={(event) =>
                  onChange({
                    ...config,
                    episode: { ...config.episode, max_pas: Number(event.target.value) },
                  })
                }
              />
            </label>
          </fieldset>
        </div>
      </div>

      <div className="panel">
        <h3>
          Validation serveur{" "}
          {validating && <span className="muted">(en cours…)</span>}
        </h3>
        <ErrorList errors={apiErrors} title="Erreur de requête" />
        {validation && (
          <>
            <p>
              <span className={`badge ${validation.valid ? "ok" : "bad"}`}>
                {validation.valid ? "Valide" : "Invalide"}
              </span>{" "}
              <span className={`badge ${validation.subject_compliant ? "ok" : "warn"}`}>
                {validation.subject_compliant ? "Conforme au sujet" : "Hors sujet"}
              </span>{" "}
              <span className="muted">mode {validation.mode}</span>
            </p>
            <ErrorList errors={validation.errors} title="Erreurs bloquantes" />
            <ErrorList
              errors={validation.warnings}
              title="Avertissements"
              variant="warning"
            />
            <p className="muted">
              Distances BFS référence :{" "}
              {validation.reference_distances
                .map((value) => (value === null ? "∞" : String(value)))
                .join(", ")}{" "}
              — variante :{" "}
              {validation.variant_distances
                .map((value) => (value === null ? "∞" : String(value)))
                .join(", ")}
            </p>
          </>
        )}
      </div>
    </section>
  );
}
