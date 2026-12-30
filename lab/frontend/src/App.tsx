import { useCallback, useEffect, useState } from "react";

import { ApiError, api } from "./api";
import type {
  ApiErrorItem,
  ConfigPayload,
  ConfigValidationResponse,
} from "./types";
import { ConfigView } from "./views/ConfigView";
import { HistoryView } from "./views/HistoryView";
import { PolicyView } from "./views/PolicyView";
import { TrainingView } from "./views/TrainingView";

type Tab = "config" | "training" | "history" | "policy";

const TABS: { id: Tab; label: string }[] = [
  { id: "config", label: "Configuration" },
  { id: "training", label: "Entraînement" },
  { id: "history", label: "Historique & analyse" },
  { id: "policy", label: "Politique & rejeu" },
];

export default function App() {
  const [tab, setTab] = useState<Tab>("config");
  const [config, setConfig] = useState<ConfigPayload | null>(null);
  const [validation, setValidation] = useState<ConfigValidationResponse | null>(null);
  const [validating, setValidating] = useState(false);
  const [apiErrors, setApiErrors] = useState<ApiErrorItem[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  const loadPreset = useCallback(async () => {
    setApiErrors([]);
    try {
      const preset = await api.getPreset();
      setConfig(preset);
    } catch (error) {
      if (error instanceof ApiError) {
        setApiErrors(error.errors);
      } else {
        setApiErrors([
          {
            code: "erreur_reseau",
            champ: "",
            message: "Impossible de joindre le backend FastAPI.",
          },
        ]);
      }
    }
  }, []);

  useEffect(() => {
    void loadPreset();
  }, [loadPreset]);

  useEffect(() => {
    if (!config) return;
    let cancelled = false;
    setValidating(true);
    const timer = window.setTimeout(() => {
      void (async () => {
        try {
          const result = await api.validateConfig(config);
          if (!cancelled) {
            setValidation(result);
            setApiErrors([]);
          }
        } catch (error) {
          if (!cancelled) {
            setValidation(null);
            if (error instanceof ApiError) {
              setApiErrors(error.errors);
            }
          }
        } finally {
          if (!cancelled) setValidating(false);
        }
      })();
    }, 150);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [config]);

  function openPolicy(runId: string) {
    setSelectedRunId(runId);
    setTab("policy");
  }

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>Convoyeur RL — Laboratoire</h1>
          <p className="muted">
            Les règles du convoyeur, du BFS et du Q-learning sont exécutées uniquement par le
            moteur Python côté serveur ; cette interface consomme exclusivement l'API.
          </p>
        </div>
        <nav className="tabs" aria-label="Navigation principale">
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={tab === item.id ? "active" : ""}
              aria-current={tab === item.id ? "page" : undefined}
              onClick={() => setTab(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </header>

      <main>
        {!config && apiErrors.length > 0 && (
          <div className="notice notice-error" role="alert">
            <strong>Backend indisponible</strong>
            <ul>
              {apiErrors.map((issue, index) => (
                <li key={index}>{issue.message}</li>
              ))}
            </ul>
            <button type="button" onClick={() => void loadPreset()}>
              Réessayer
            </button>
          </div>
        )}
        {!config && apiErrors.length === 0 && <p className="muted">Chargement…</p>}
        {config && tab === "config" && (
          <ConfigView
            config={config}
            validation={validation}
            validating={validating}
            apiErrors={apiErrors}
            onChange={setConfig}
            onReloadPreset={() => void loadPreset()}
          />
        )}
        {config && tab === "training" && (
          <TrainingView config={config} validation={validation} />
        )}
        {tab === "history" && <HistoryView onOpenPolicy={openPolicy} />}
        {tab === "policy" && <PolicyView initialRunId={selectedRunId} />}
      </main>
    </div>
  );
}
