import { useCallback, useEffect, useState, type FormEvent } from "react";

import { ApiError, api } from "../api";
import type {
  ApiErrorItem,
  ConfigPayload,
  ConfigValidationResponse,
  ExplorationMode,
  RunDetail,
  TrainingPayload,
} from "../types";
import { ErrorList } from "../components/ErrorList";
import { formatSeedList, parseSeedList } from "../seedInput";

interface TrainingViewProps {
  config: ConfigPayload;
  validation: ConfigValidationResponse | null;
}

const TERMINAL = new Set(["terminé", "échoué", "annulé"]);

const DEFAULT_TRAINING: TrainingPayload = {
  alpha: 0.1,
  gamma: 0.95,
  episodes: 1500,
  modes_exploration: ["fixe", "decroissant"],
  graines_entrainement: [11, 22, 33],
  eps_fixe: 0.2,
  eps_debut: 1.0,
  eps_fin: 0.05,
  graines_evaluation: Array.from({ length: 100 }, (_, index) => 101 + index),
};

function isActive(run: RunDetail): boolean {
  return !TERMINAL.has(run.status);
}

export function TrainingView({ config, validation }: TrainingViewProps) {
  const [alpha, setAlpha] = useState(DEFAULT_TRAINING.alpha);
  const [gamma, setGamma] = useState(DEFAULT_TRAINING.gamma);
  const [episodes, setEpisodes] = useState(DEFAULT_TRAINING.episodes);
  const [modes, setModes] = useState<ExplorationMode[]>(
    DEFAULT_TRAINING.modes_exploration,
  );
  const [trainSeedsText, setTrainSeedsText] = useState(
    formatSeedList(DEFAULT_TRAINING.graines_entrainement),
  );
  const [epsFixe, setEpsFixe] = useState(DEFAULT_TRAINING.eps_fixe);
  const [epsDebut, setEpsDebut] = useState(DEFAULT_TRAINING.eps_debut);
  const [epsFin, setEpsFin] = useState(DEFAULT_TRAINING.eps_fin);
  const [evalSeedsText, setEvalSeedsText] = useState("101-200");
  const [name, setName] = useState("");
  const [runs, setRuns] = useState<RunDetail[]>([]);
  const [errors, setErrors] = useState<ApiErrorItem[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const refreshActive = useCallback(async () => {
    try {
      const pending = await api.listRuns({ status: "en attente", limit: 100 });
      const running = await api.listRuns({ status: "en cours", limit: 100 });
      const summaries = [...pending.items, ...running.items];
      if (summaries.length === 0) return;
      const details = await Promise.all(summaries.map((run) => api.getRun(run.id)));
      setRuns((current) => {
        const known = new Map(current.map((run) => [run.id, run]));
        for (const detail of details) {
          known.set(detail.id, detail);
        }
        return Array.from(known.values()).sort((a, b) =>
          b.created_at.localeCompare(a.created_at),
        );
      });
    } catch {
      // Le polling reprendra au prochain cycle.
    }
  }, []);

  useEffect(() => {
    void refreshActive();
  }, [refreshActive]);

  useEffect(() => {
    if (!runs.some(isActive)) return;
    const timer = window.setInterval(() => {
      void (async () => {
        const active = runs.filter(isActive);
        const updates = await Promise.all(
          active.map(async (run) => {
            try {
              return await api.getRun(run.id);
            } catch {
              return run;
            }
          }),
        );
        setRuns((current) =>
          current.map((run) => updates.find((item) => item.id === run.id) ?? run),
        );
      })();
    }, 1000);
    return () => window.clearInterval(timer);
  }, [runs]);

  function toggleMode(mode: ExplorationMode) {
    setModes((current) =>
      current.includes(mode)
        ? current.filter((item) => item !== mode)
        : [...current, mode],
    );
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setErrors([]);
    if (modes.length === 0) {
      setErrors([
        {
          code: "requete_invalide",
          champ: "training.modes_exploration",
          message: "Sélectionnez au moins un mode d'exploration.",
        },
      ]);
      return;
    }
    const training: TrainingPayload = {
      alpha: Number(alpha),
      gamma: Number(gamma),
      episodes: Number(episodes),
      modes_exploration: modes,
      graines_entrainement: parseSeedList(trainSeedsText),
      eps_fixe: Number(epsFixe),
      eps_debut: Number(epsDebut),
      eps_fin: Number(epsFin),
      graines_evaluation: parseSeedList(evalSeedsText),
    };
    setSubmitting(true);
    try {
      const created = await api.createRuns({
        config,
        training,
        nom: name.trim() ? name.trim() : null,
      });
      setRuns((current) => [...created.runs, ...current]);
    } catch (error) {
      if (error instanceof ApiError) {
        setErrors(error.errors);
      } else {
        setErrors([
          { code: "erreur_reseau", champ: "", message: String(error) },
        ]);
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCancel(runId: string) {
    try {
      const updated = await api.cancelRun(runId);
      setRuns((current) => current.map((run) => (run.id === runId ? updated : run)));
    } catch (error) {
      if (error instanceof ApiError) {
        setErrors(error.errors);
      }
    }
  }

  return (
    <section className="view">
      <h2>Entraînement</h2>
      {validation && !validation.valid && (
        <ErrorList
          errors={validation.errors}
          title="La configuration courante est invalide : corrigez-la avant de lancer."
        />
      )}
      {validation?.valid && !validation.subject_compliant && (
        <div className="notice notice-warning" role="status">
          Mode libre : les runs lancés seront marqués « hors sujet ».
        </div>
      )}
      <div className="training-layout">
        <form className="panel form-grid" onSubmit={handleSubmit}>
          <h3>Paramètres d'apprentissage</h3>
          <label>
            Nom (optionnel)
            <input
              type="text"
              maxLength={80}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
          <label>
            Alpha (α)
            <input
              type="number"
              step="any"
              min="0.0001"
              max="1"
              value={alpha}
              onChange={(event) => setAlpha(Number(event.target.value))}
            />
          </label>
          <label>
            Gamma (γ)
            <input
              type="number"
              step="any"
              min="0"
              max="0.999"
              value={gamma}
              onChange={(event) => setGamma(Number(event.target.value))}
            />
          </label>
          <label>
            Épisodes
            <input
              type="number"
              min="1"
              max="10000"
              value={episodes}
              onChange={(event) => setEpisodes(Number(event.target.value))}
            />
          </label>
          <fieldset>
            <legend>Modes d'exploration</legend>
            <label className="inline-field">
              <input
                type="checkbox"
                checked={modes.includes("fixe")}
                onChange={() => toggleMode("fixe")}
              />
              Epsilon fixe
            </label>
            <label className="inline-field">
              <input
                type="checkbox"
                checked={modes.includes("decroissant")}
                onChange={() => toggleMode("decroissant")}
              />
              Epsilon décroissant
            </label>
          </fieldset>
          <label>
            Graines d'entraînement (ex. 11, 22, 33)
            <input
              type="text"
              value={trainSeedsText}
              onChange={(event) => setTrainSeedsText(event.target.value)}
            />
          </label>
          <label>
            Epsilon fixe
            <input
              type="number"
              step="any"
              min="0"
              max="1"
              value={epsFixe}
              onChange={(event) => setEpsFixe(Number(event.target.value))}
            />
          </label>
          <label>
            Epsilon début (décroissant)
            <input
              type="number"
              step="any"
              min="0"
              max="1"
              value={epsDebut}
              onChange={(event) => setEpsDebut(Number(event.target.value))}
            />
          </label>
          <label>
            Epsilon fin (décroissant)
            <input
              type="number"
              step="any"
              min="0"
              max="1"
              value={epsFin}
              onChange={(event) => setEpsFin(Number(event.target.value))}
            />
          </label>
          <label>
            Graines d'évaluation (ex. 101-200)
            <input
              type="text"
              value={evalSeedsText}
              onChange={(event) => setEvalSeedsText(event.target.value)}
            />
          </label>
          <button type="submit" disabled={submitting || !validation?.valid}>
            {submitting ? "Lancement…" : "Lancer les runs"}
          </button>
          <ErrorList errors={errors} title="Échec de la demande" />
        </form>

        <div className="panel">
          <h3>Runs de cette session</h3>
          {runs.length === 0 && <p className="muted">Aucun run suivi pour le moment.</p>}
          <ul className="run-list">
            {runs.map((run) => (
              <li key={run.id} className="run-card">
                <div className="run-head">
                  <strong>{run.name}</strong>
                  <span className={`badge status-${run.status.replace(/\s/g, "-")}`}>
                    {run.status}
                  </span>
                </div>
                <div className="progress" aria-label={`Progression ${run.progress.percent} %`}>
                  <div
                    className="progress-bar"
                    style={{ width: `${Math.min(100, run.progress.percent)}%` }}
                  />
                </div>
                <p className="muted">
                  {run.exploration_mode} · graine {run.seed} ·{" "}
                  {run.progress.episodes_done}/{run.progress.episodes_total} épisodes (
                  {run.progress.percent.toFixed(1)} %)
                </p>
                {run.error && <p className="error-text">{run.error}</p>}
                {isActive(run) && (
                  <button type="button" onClick={() => void handleCancel(run.id)}>
                    Annuler
                  </button>
                )}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
