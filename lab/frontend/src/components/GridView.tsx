import type { GridPayload, PolicyCell } from "../types";

export type CellTool = "mur" | "A" | "B" | "depot" | "depart" | "effacer";

const KIND_LABEL: Record<string, string> = {
  mur: "Mur",
  A: "A",
  B: "B",
  depot: "D",
  depart: "S",
  vide: "",
};

function kindAt(grid: GridPayload, x: number, y: number): string {
  const has = (coord: [number, number]) => coord[0] === x && coord[1] === y;
  if (grid.murs.some(has)) return "mur";
  if (has(grid.A)) return "A";
  if (has(grid.B)) return "B";
  if (has(grid.depot)) return "depot";
  if (grid.departs.some(has)) return "depart";
  return "vide";
}

function startIndexAt(grid: GridPayload, x: number, y: number): number {
  return grid.departs.findIndex(([cx, cy]) => cx === x && cy === y);
}

interface ConfigGridProps {
  grid: GridPayload;
  tool: CellTool;
  onCellClick: (x: number, y: number) => void;
}

/** Grille éditable : affiche l'état de la configuration et transmet les clics. */
export function ConfigGrid({ grid, tool, onCellClick }: ConfigGridProps) {
  const cells = [];
  for (let x = 0; x < grid.n; x += 1) {
    for (let y = 0; y < grid.n; y += 1) {
      const kind = kindAt(grid, x, y);
      const startIndex = kind === "depart" ? startIndexAt(grid, x, y) : -1;
      cells.push(
        <button
          type="button"
          key={`${x}-${y}`}
          className={`grid-cell kind-${kind}`}
          data-testid={`config-cell-${x}-${y}`}
          data-kind={kind}
          onClick={() => onCellClick(x, y)}
          aria-label={`Case (${x}, ${y}) ${KIND_LABEL[kind] || "vide"}`}
          title={`(${x}, ${y}) — outil ${tool}`}
        >
          {kind === "depart" ? `S${startIndex}` : KIND_LABEL[kind]}
        </button>,
      );
    }
  }
  return (
    <div className="grid-board" style={{ gridTemplateColumns: `repeat(${grid.n}, 1fr)` }}>
      {cells}
    </div>
  );
}

const ACTION_ARROWS: Record<string, string> = {
  nord: "↑",
  sud: "↓",
  est: "→",
  ouest: "←",
};

interface PolicyGridProps {
  grid: GridPayload;
  cells: PolicyCell[];
  showQValues?: boolean;
  highlight?: [number, number] | null;
  agent?: [number, number] | null;
}

/** Grille de politique : affiche les cellules et actions renvoyées par l'API. */
export function PolicyGrid({
  grid,
  cells,
  showQValues = false,
  highlight = null,
  agent = null,
}: PolicyGridProps) {
  return (
    <div className="grid-board" style={{ gridTemplateColumns: `repeat(${grid.n}, 1fr)` }}>
      {cells.map((cell) => {
        const isAgent = agent !== null && agent[0] === cell.x && agent[1] === cell.y;
        const isHighlight =
          highlight !== null && highlight[0] === cell.x && highlight[1] === cell.y;
        const arrows = cell.greedy_action_names
          .map((name) => ACTION_ARROWS[name] ?? name)
          .join(" ");
        return (
          <div
            key={`${cell.x}-${cell.y}`}
            className={[
              "grid-cell",
              `kind-${cell.kind}`,
              cell.visited ? "visited" : "unvisited",
              isHighlight ? "highlight" : "",
              isAgent ? "agent" : "",
            ].join(" ")}
            data-testid={`policy-cell-${cell.x}-${cell.y}`}
            title={`(${cell.x}, ${cell.y}) état ${cell.state} Q=${cell.q_values
              .map((value) => value.toFixed(2))
              .join(" / ")}`}
          >
            <span className="cell-kind">
              {cell.kind === "depart" ? "S" : KIND_LABEL[cell.kind] ?? cell.kind}
              {isAgent ? " ●" : ""}
            </span>
            <span className="cell-arrows">{arrows}</span>
            {showQValues && (
              <span className="cell-q">
                {cell.q_values.map((value) => value.toFixed(1)).join(" ")}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
