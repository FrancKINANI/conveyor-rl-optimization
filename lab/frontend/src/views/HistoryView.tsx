import { useCallback, useEffect, useState } from "react";

import { ApiError, api, formatPercent } from "../api";
import type {
  ApiErrorItem,
  ExportArtifact,
  Mode,
  RunDetail,
  RunMetricsResponse,
  RunStatus,
  RunSummary,
} from "../types";
import { ErrorList } from "../components/ErrorList";
import { LineChart } from "../components/LineChart";

interface HistoryViewProps {
  onOpenPolicy: (runId: string) => void;
}

const STATUSES: RunStatus[] = ["en attente", "en cours", "terminé", "échoué", "annulé"];
const PAGE_SIZE = 10;

const CSV_ARTIFACTS: { artifact: ExportArtifact; label: string }[] = [
  { artifact: "journal", label: "Journal de transitions (CSV)" },
  { artifact: "episodes", label: "Épisodes d'entraînement (CSV)" },
  { artifact: "evaluation", label: "Métriques d'évaluation (CSV)" },
  { artifact: "evaluation_episodes", label: "Épisodes d'évaluation (CSV)" },
];

export function HistoryView({ onOpenPolicy }: HistoryViewProps) {
  const [status, setStatus] = useState<RunStatus | "">("");
  const [mode, setMode] = useState<Mode | "">("");
  const [explorationMode, setExplorationMode] = useState("");
  const [seed, setSeed] = useState("");
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<RunSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [metrics, setMetrics] = useState<RunMetricsResponse | null>(null);
  const [errors, setErrors] = useState<ApiErrorItem[]>([]);

  const loadList = useCallback(async () => {
    try {
      const response = await api.listRuns({
        status,
        mode,
        exploration_mode: explorationMode,
        seed,
        limit: PAGE_SIZE,
        offset,
      });
      setItems(response.items);
      setTotal(response.total);
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.errors);
    }
  }, [status, mode, explorationMode, seed, offset]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  async function selectRun(runId: string) {
    setSelectedId(runId);
    setDetail(null);
    setMetrics(null);
    setErrors([]);
    try {
      const [runDetail, runMetrics] = await Promise.all([
        api.getRun(runId),
        api.getMetrics(runId).catch(() => null),
      ]);
      setDetail(runDetail);
      setMetrics(runMetrics);
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.errors);
    }
  }

  async function handleDelete(runId: string) {
    setErrors([]);
    try {
      await api.deleteRun(runId);
      if (selectedId === runId) {
        setSelectedId(null);
        setDetail(null);
        setMetrics(null);
      }
      await loadList();
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.errors);
    }
  }

  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const maxPage = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section className="view">
      <h2>Historique et analyse</h2>
      <ErrorList errors={errors} title="Erreur" />
      <div className="panel filters">
        <label>
          Statut
          <select
            aria-label="Filtre statut"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value as RunStatus | "");
              setOffset(0);
            }}
          >
            <option value="">Tous</option>
            {STATUSES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <label>
          Mode
          <select
            aria-label="Filtre mode"
            value={mode}
            onChange={(event) => {
              setMode(event.target.value as Mode | "");
              setOffset(0);
            }}
          >
            <option value="">Tous</option>
            <option value="strict">strict</option>
            <option value="libre">libre</option>
          </select>
        </label>
        <label>
          Exploration
          <select
            aria-label="Filtre exploration"
            value={explorationMode}
            onChange={(event) => {
              setExplorationMode(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">Toutes</option>
            <option value="fixe">fixe</option>
            <option value="decroissant">décroissant</option>
          </select>
        </label>
        <label>
          Graine
          <input
            type="number"
            aria-label="Filtre graine"
            min={0}
            value={seed}
            onChange={(event) => {
              setSeed(event.target.value);
              setOffset(0);
            }}
          />
        </label>
      </div>

      <div className="panel">
        <table className="run-table">
          <thead>
            <tr>
              <th>Nom</th>
              <th>Statut</th>
              <th>Mode</th>
              <th>Exploration</th>
              <th>Graine</th>
              <th>Créé le</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {items.map((run) => (
              <tr key={run.id} className={selectedId === run.id ? "selected" : ""}>
                <td>
                  {run.name}
                  {!run.subject_compliant && <span className="badge warn">hors sujet</span>}
                </td>
                <td>{run.status}</td>
                <td>{run.mode}</td>
                <td>{run.exploration_mode}</td>
                <td>{run.seed}</td>
                <td>{new Date(run.created_at).toLocaleString("fr-FR")}</td>
                <td>
                  <button type="button" onClick={() => void selectRun(run.id)}>
                    Consulter
                  </button>
                </td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr>
                <td colSpan={7} className="muted">
                  Aucun run.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        <div className="row pagination">
          <button
            type="button"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
          >
            Précédent
          </button>
          <span className="muted">
            Page {page} / {maxPage} ({total} runs)
          </span>
          <button
            type="button"
            disabled={offset + PAGE_SIZE >= total}
            onClick={() => setOffset(offset + PAGE_SIZE)}
          >
            Suivant
          </button>
        </div>
      </div>

      {detail && (
        <div className="panel">
          <div className="view-header">
            <h3>{detail.name}</h3>
            <div className="row">
              <a
                className="button-link"
                href={api.exportUrl(detail.id, "json")}
                target="_blank"
                rel="noreferrer"
              >
                Export JSON
              </a>
              {detail.status === "terminé" && (
                <button type="button" onClick={() => onOpenPolicy(detail.id)}>
                  Voir la politique et le rejeu
                </button>
              )}
              <button
                type="button"
                className="danger"
                disabled={detail.status === "en attente" || detail.status === "en cours"}
                onClick={() => void handleDelete(detail.id)}
              >
                Supprimer
              </button>
            </div>
          </div>
          <dl className="summary-list">
            <div>
              <dt>Statut</dt>
              <dd>{detail.status}</dd>
            </div>
            <div>
              <dt>Version moteur</dt>
              <dd>{detail.engine_version}</dd>
            </div>
            <div>
              <dt>Conformité sujet</dt>
              <dd>{detail.subject_compliant ? "oui" : "non (hors sujet)"}</dd>
            </div>
            <div>
              <dt>Hyperparamètres</dt>
              <dd>
                α={detail.training.alpha}, γ={detail.training.gamma}, ε fixe=
                {detail.training.eps_fixe}, ε {detail.training.eps_debut}→
                {detail.training.eps_fin}, {detail.training.episodes} épisodes
              </dd>
            </div>
            <div>
              <dt>Graines d'évaluation</dt>
              <dd>{detail.training.graines_evaluation.length} graines</dd>
            </div>
          </dl>
          {detail.error && <p className="error-text">{detail.error}</p>}
          {detail.status === "terminé" && (
            <div className="export-links">
              {CSV_ARTIFACTS.map((item) => (
                <a
                  key={item.artifact}
                  href={api.exportUrl(detail.id, "csv", item.artifact)}
                  download
                >
                  {item.label}
                </a>
              ))}
            </div>
          )}

          {metrics && (
            <>
              <div className="metric-cards">
                <div className="metric-card">
                  <span className="muted">Réussite (fenêtre finale)</span>
                  <strong>{formatPercent(metrics.training.final_success_rate)}</strong>
                </div>
                <div className="metric-card">
                  <span className="muted">Récompense moyenne finale</span>
                  <strong>{metrics.training.final_mean_return.toFixed(2)}</strong>
                </div>
                <div className="metric-card">
                  <span className="muted">États visités</span>
                  <strong>{metrics.visited_states.length}</strong>
                </div>
              </div>
              <div className="charts">
                <LineChart
                  title="Taux de réussite (moyenne mobile)"
                  series={[
                    {
                      name: `moyenne mobile ${metrics.training.moving_average_window}`,
                      values: metrics.training.moving_average_success_rate,
                      color: "#2563eb",
                    },
                  ]}
                  yMin={0}
                  yMax={1}
                />
                <LineChart
                  title="Récompense cumulée (moyenne mobile)"
                  series={[
                    {
                      name: `moyenne mobile ${metrics.training.moving_average_window}`,
                      values: metrics.training.moving_average_return,
                      color: "#16a34a",
                    },
                  ]}
                />
              </div>
              <h4>Évaluation (graine d'entraînement {metrics.evaluation.training_seed})</h4>
              <table className="run-table">
                <thead>
                  <tr>
                    <th>Scénario</th>
                    <th>Reset</th>
                    <th>Politique</th>
                    <th>Réussite</th>
                    <th>Récompense moyenne</th>
                    <th>Pas moyens (succès)</th>
                    <th>Troncature</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(metrics.evaluation.scenarios).flatMap(
                    ([scenario, data]) =>
                      Object.entries(data.policies).map(([policy, summary]) => (
                        <tr key={`${scenario}-${policy}`}>
                          <td>{scenario}</td>
                          <td>{data.reset_value}</td>
                          <td>{policy}</td>
                          <td>{formatPercent(summary.success_rate)}</td>
                          <td>{summary.mean_return.toFixed(2)}</td>
                          <td>
                            {summary.mean_steps_success === null
                              ? "—"
                              : summary.mean_steps_success.toFixed(2)}
                          </td>
                          <td>{formatPercent(summary.truncation_rate)}</td>
                        </tr>
                      )),
                  )}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </section>
  );
}
