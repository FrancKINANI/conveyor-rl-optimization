import { useCallback, useEffect, useState } from "react";

import { ApiError, api } from "../api";
import type {
  ApiErrorItem,
  RunPolicyResponse,
  RunSummary,
  RunTrajectoryResponse,
} from "../types";
import { ErrorList } from "../components/ErrorList";
import { PolicyGrid } from "../components/GridView";

interface PolicyViewProps {
  initialRunId: string | null;
}

const SPEEDS = [
  { label: "Lent (1 s)", value: 1000 },
  { label: "Normal (500 ms)", value: 500 },
  { label: "Rapide (200 ms)", value: 200 },
];

export function PolicyView({ initialRunId }: PolicyViewProps) {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [runId, setRunId] = useState<string | null>(initialRunId);
  const [policy, setPolicy] = useState<RunPolicyResponse | null>(null);
  const [counter, setCounter] = useState<number | null>(null);
  const [showQ, setShowQ] = useState(false);
  const [errors, setErrors] = useState<ApiErrorItem[]>([]);

  const [scenario, setScenario] = useState<"reference" | "variante">("reference");
  const [policyChoice, setPolicyChoice] = useState<"apprise" | "aleatoire">("apprise");
  const [evalSeed, setEvalSeed] = useState("");
  const [startIndex, setStartIndex] = useState("");
  const [trajectory, setTrajectory] = useState<RunTrajectoryResponse | null>(null);
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(500);

  useEffect(() => {
    if (initialRunId) {
      setRunId(initialRunId);
    }
  }, [initialRunId]);

  useEffect(() => {
    void (async () => {
      try {
        const response = await api.listRuns({ status: "terminé", limit: 100 });
        setRuns(response.items);
        setRunId((current) => current ?? response.items[0]?.id ?? null);
      } catch (error) {
        if (error instanceof ApiError) setErrors(error.errors);
      }
    })();
  }, []);

  const loadPolicy = useCallback(async (selectedRun: string, selectedCounter: number | null) => {
    setErrors([]);
    try {
      const response = await api.getPolicy(
        selectedRun,
        selectedCounter === null ? undefined : selectedCounter,
      );
      setPolicy(response);
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.errors);
    }
  }, []);

  useEffect(() => {
    if (!runId) {
      setPolicy(null);
      return;
    }
    void loadPolicy(runId, counter);
  }, [runId, counter, loadPolicy]);

  useEffect(() => {
    setCounter(null);
    setPolicy(null);
    setTrajectory(null);
    setFrame(0);
    setPlaying(false);
  }, [runId]);

  async function replay() {
    if (!runId) return;
    setErrors([]);
    try {
      const response = await api.getTrajectory(runId, {
        scenario,
        policy: policyChoice,
        evaluation_seed: evalSeed.trim() ? Number(evalSeed) : undefined,
        start_index: startIndex !== "" ? Number(startIndex) : undefined,
      });
      setTrajectory(response);
      setFrame(0);
      setPlaying(false);
    } catch (error) {
      if (error instanceof ApiError) setErrors(error.errors);
    }
  }

  useEffect(() => {
    if (!playing || !trajectory) return;
    const total = trajectory.transitions.length;
    const timer = window.setInterval(() => {
      setFrame((current) => {
        if (current >= total) {
          setPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, speed);
    return () => window.clearInterval(timer);
  }, [playing, speed, trajectory]);

  const totalFrames = trajectory ? trajectory.transitions.length : 0;
  const lastStep = trajectory && frame > 0 ? trajectory.transitions[frame - 1] : null;
  const agent: [number, number] | null = trajectory
    ? frame === 0
      ? trajectory.starts[trajectory.start_index]
      : [trajectory.transitions[frame - 1].next_x, trajectory.transitions[frame - 1].next_y]
    : null;
  const currentCounter = trajectory
    ? frame === 0
      ? trajectory.reset_value
      : trajectory.transitions[frame - 1].next_counter
    : null;

  return (
    <section className="view">
      <h2>Politique et rejeu</h2>
      <ErrorList errors={errors} title="Erreur" />
      <div className="panel filters">
        <label>
          Run terminé
          <select
            aria-label="Choix du run"
            value={runId ?? ""}
            onChange={(event) => setRunId(event.target.value || null)}
          >
            {runs.length === 0 && <option value="">Aucun run terminé</option>}
            {runs.map((run) => (
              <option key={run.id} value={run.id}>
                {run.name} · graine {run.seed}
              </option>
            ))}
          </select>
        </label>
        <label className="inline-field">
          <input
            type="checkbox"
            checked={showQ}
            onChange={(event) => setShowQ(event.target.checked)}
          />
          Afficher les valeurs Q
        </label>
      </div>

      {policy && (
        <div className="policy-layout">
          <div className="panel">
            <div className="view-header">
              <h3>Politique gloutonne</h3>
              <div className="row" role="group" aria-label="Compteur">
                {Array.from({ length: policy.counter_max + 1 }, (_, value) => (
                  <button
                    key={value}
                    type="button"
                    className={policy.counter === value ? "active" : ""}
                    aria-pressed={policy.counter === value}
                    onClick={() => setCounter(value)}
                  >
                    compteur {value}
                  </button>
                ))}
              </div>
            </div>
            <PolicyGrid
              grid={policy.grid}
              cells={policy.cells}
              showQValues={showQ}
              agent={agent}
            />
            <p className="muted">
              {policy.visited_states.length} états visités · {policy.unvisited_states.length}{" "}
              états non visités. Les cases grisées n'ont pas été visitées à l'entraînement.
            </p>
          </div>

          <div className="panel">
            <h3>Rejeu de trajectoire</h3>
            <div className="form-grid">
              <label>
                Scénario
                <select
                  aria-label="Scénario"
                  value={scenario}
                  onChange={(event) =>
                    setScenario(event.target.value as "reference" | "variante")
                  }
                >
                  <option value="reference">Référence</option>
                  <option value="variante">Variante</option>
                </select>
              </label>
              <label>
                Politique
                <select
                  aria-label="Politique rejouée"
                  value={policyChoice}
                  onChange={(event) =>
                    setPolicyChoice(event.target.value as "apprise" | "aleatoire")
                  }
                >
                  <option value="apprise">Apprise (gloutonne)</option>
                  <option value="aleatoire">Aléatoire</option>
                </select>
              </label>
              <label>
                Graine d'évaluation
                <input
                  type="number"
                  aria-label="Graine d'évaluation"
                  min={0}
                  placeholder="première graine"
                  value={evalSeed}
                  onChange={(event) => setEvalSeed(event.target.value)}
                />
              </label>
              <label>
                Départ (index)
                <select
                  aria-label="Index du départ"
                  value={startIndex}
                  onChange={(event) => setStartIndex(event.target.value)}
                >
                  <option value="">Automatique (selon la graine)</option>
                  {policy.grid.departs.map(([x, y], index) => (
                    <option key={`${x}-${y}`} value={index}>
                      S{index} ({x}, {y})
                    </option>
                  ))}
                </select>
              </label>
              <button type="button" onClick={() => void replay()}>
                Rejouer
              </button>
            </div>

            {trajectory && (
              <>
                <p className="trajectory-summary">
                  <span className="badge ok">
                    {trajectory.success ? "Réussite" : "Échec"}
                  </span>{" "}
                  <span className="muted">
                    départ S{trajectory.start_index} · graine {trajectory.evaluation_seed} ·
                    reset {trajectory.reset_value} · récompense {trajectory.total_reward} ·
                    longueur {trajectory.length}
                  </span>
                </p>
                <div className="playback-controls">
                  <button
                    type="button"
                    onClick={() => {
                      if (frame >= totalFrames) setFrame(0);
                      setPlaying((current) => !current);
                    }}
                  >
                    {playing ? "Pause" : "Lecture"}
                  </button>
                  <button
                    type="button"
                    disabled={frame === 0}
                    onClick={() => {
                      setPlaying(false);
                      setFrame((current) => Math.max(0, current - 1));
                    }}
                  >
                    Pas précédent
                  </button>
                  <button
                    type="button"
                    disabled={frame >= totalFrames}
                    onClick={() => {
                      setPlaying(false);
                      setFrame((current) => Math.min(totalFrames, current + 1));
                    }}
                  >
                    Pas suivant
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setPlaying(false);
                      setFrame(0);
                    }}
                  >
                    Réinitialiser
                  </button>
                  <label className="inline-field">
                    Vitesse
                    <select
                      aria-label="Vitesse"
                      value={speed}
                      onChange={(event) => setSpeed(Number(event.target.value))}
                    >
                      {SPEEDS.map((item) => (
                        <option key={item.value} value={item.value}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <p className="muted" data-testid="trajectory-progress">
                  Étape {frame} / {totalFrames}
                </p>
                <dl className="summary-list">
                  <div>
                    <dt>Position</dt>
                    <dd>
                      ({agent?.[0]}, {agent?.[1]})
                    </dd>
                  </div>
                  <div>
                    <dt>Compteur</dt>
                    <dd>{currentCounter}</dd>
                  </div>
                  <div>
                    <dt>Dernière action</dt>
                    <dd>{lastStep ? `${lastStep.action_name} → (${lastStep.next_x}, ${lastStep.next_y})` : "—"}</dd>
                  </div>
                  <div>
                    <dt>Récompense</dt>
                    <dd>{lastStep ? lastStep.reward : "—"}</dd>
                  </div>
                </dl>
                {lastStep && (
                  <p className="events">
                    {lastStep.blocked && <span className="badge warn">bloqué</span>}
                    {lastStep.transferred && <span className="badge ok">transfert A → B</span>}
                    {lastStep.terminated && <span className="badge ok">terminé</span>}
                    {lastStep.truncated && <span className="badge warn">tronqué</span>}
                  </p>
                )}
                {totalFrames === 0 && (
                  <p className="muted">Aucune transition : l'épisode est vide.</p>
                )}
                <table className="run-table compact">
                  <thead>
                    <tr>
                      <th>Pas</th>
                      <th>Position</th>
                      <th>Compteur</th>
                      <th>Action</th>
                      <th>Récompense</th>
                      <th>Événement</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trajectory.transitions.slice(0, frame).map((step) => (
                      <tr key={step.step} className={step.step === frame ? "selected" : ""}>
                        <td>{step.step}</td>
                        <td>
                          ({step.x}, {step.y}) → ({step.next_x}, {step.next_y})
                        </td>
                        <td>
                          {step.counter} → {step.next_counter}
                        </td>
                        <td>{step.action_name}</td>
                        <td>{step.reward}</td>
                        <td>
                          {step.blocked ? "bloqué " : ""}
                          {step.transferred ? "transfert " : ""}
                          {step.terminated ? "terminé " : ""}
                          {step.truncated ? "tronqué" : ""}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
