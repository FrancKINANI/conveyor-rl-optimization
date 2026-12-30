import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import type {
  ConfigPayload,
  ConfigValidationResponse,
  RunDetail,
  RunMetricsResponse,
  RunPolicyResponse,
  RunTrajectoryResponse,
} from "./types";
import { installMockFetch } from "./test/mockBackend";

const preset: ConfigPayload = {
  mode: "strict",
  grille: {
    n: 5,
    murs: [
      [2, 2],
      [3, 1],
      [3, 3],
    ],
    A: [4, 0],
    B: [4, 2],
    depot: [3, 0],
    departs: [
      [3, 2],
      [0, 4],
    ],
  },
  actions: ["nord", "sud", "est", "ouest"],
  compteur: { max: 2, initial: 0, reset_initial: 2, reset_variante: 1 },
  recompenses: { pas: -1, bloque: -3, reussite: 20, echec: -20, convention: "additive" },
  episode: { max_pas: 50 },
};

const validation: ConfigValidationResponse = {
  mode: "strict",
  valid: true,
  subject_compliant: true,
  errors: [],
  warnings: [],
  reference_distances: [7, 7],
  variant_distances: [8, 8],
};

const training = {
  alpha: 0.1,
  gamma: 0.95,
  episodes: 1500,
  modes_exploration: ["fixe", "decroissant"] as const,
  graines_entrainement: [11, 22, 33],
  eps_fixe: 0.2,
  eps_debut: 1,
  eps_fin: 0.05,
  graines_evaluation: Array.from({ length: 100 }, (_, index) => 101 + index),
};

function runDetail(overrides: Partial<RunDetail> = {}): RunDetail {
  return {
    id: "run1",
    name: "essai",
    created_at: "2026-12-30T10:00:00+00:00",
    updated_at: "2026-12-30T10:00:00+00:00",
    status: "terminé",
    mode: "strict",
    subject_compliant: true,
    exploration_mode: "fixe",
    seed: 11,
    engine_version: "0.1.0",
    progress: { episodes_done: 1500, episodes_total: 1500, percent: 100 },
    error: null,
    config: preset,
    validation,
    training: {
      ...training,
      modes_exploration: [...training.modes_exploration],
    },
    ...overrides,
  };
}

const metrics: RunMetricsResponse = {
  run_id: "run1",
  training: {
    episodes_count: 2,
    episodes: [
      {
        episode: 0,
        epsilon: 0.2,
        total_reward: -5,
        length: 10,
        success: false,
        terminated: false,
        truncated: true,
      },
      {
        episode: 1,
        epsilon: 0.2,
        total_reward: 19,
        length: 8,
        success: true,
        terminated: true,
        truncated: false,
      },
    ],
    moving_average_window: 50,
    moving_average_success_rate: [0, 0.5],
    moving_average_return: [-5, 7],
    final_window: 2,
    final_success_rate: 0.5,
    final_mean_return: 7,
  },
  evaluation: {
    training_seed: 11,
    seeds: [101, 102],
    scenarios: {
      reference: {
        reset_value: 2,
        policies: {
          aleatoire: {
            episodes: 100,
            success_rate: 0.1,
            mean_return: -20,
            mean_steps_success: 12,
            truncation_rate: 0.9,
          },
          fixe: {
            episodes: 100,
            success_rate: 1,
            mean_return: 19,
            mean_steps_success: 6.5,
            truncation_rate: 0,
          },
        },
      },
      variante: {
        reset_value: 1,
        policies: {
          fixe: {
            episodes: 100,
            success_rate: 0.5,
            mean_return: 2,
            mean_steps_success: null,
            truncation_rate: 0.5,
          },
        },
      },
    },
  },
  visited_states: [1, 2, 3],
};

function policyResponse(counter: number): RunPolicyResponse {
  const cells = [];
  for (let x = 0; x < 5; x += 1) {
    for (let y = 0; y < 5; y += 1) {
      cells.push({
        x,
        y,
        state: x * 15 + y * 3 + counter,
        kind: x === 2 && y === 2 ? "mur" : "vide",
        visited: x < 2,
        q_values: [0, 0, 0, 0],
        greedy_actions: [0],
        greedy_action_names: ["nord"],
      });
    }
  }
  return {
    run_id: "run1",
    counter,
    counter_max: 2,
    actions: ["nord", "sud", "est", "ouest"],
    grid: preset.grille,
    cells,
    visited_states: [1, 2],
    unvisited_states: [3, 4],
  };
}

const trajectory: RunTrajectoryResponse = {
  run_id: "run1",
  scenario: "reference",
  reset_value: 2,
  requested_policy: "apprise",
  policy: "fixe",
  training_seed: 11,
  evaluation_seed: 101,
  start_index: 0,
  starts: [
    [3, 2],
    [0, 4],
  ],
  success: true,
  total_reward: 18,
  length: 2,
  terminated: true,
  truncated: false,
  transitions: [
    {
      step: 1,
      state: 11,
      x: 3,
      y: 2,
      counter: 2,
      action: 3,
      action_name: "ouest",
      reward: -1,
      next_state: 9,
      next_x: 3,
      next_y: 1,
      next_counter: 1,
      terminated: false,
      truncated: false,
      blocked: false,
      transferred: false,
    },
    {
      step: 2,
      state: 9,
      x: 3,
      y: 1,
      counter: 1,
      action: 3,
      action_name: "ouest",
      reward: 19,
      next_state: 6,
      next_x: 3,
      next_y: 0,
      next_counter: 0,
      terminated: true,
      truncated: false,
      blocked: false,
      transferred: true,
    },
  ],
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("laboratoire React", () => {
  it("charge le préréglage, édite la grille et valide via l'API", async () => {
    const { calls } = installMockFetch((url, init) => {
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url === "/api/v1/config/preset") {
        return { body: preset };
      }
      if (method === "POST" && url === "/api/v1/config/validate") {
        return { body: validation };
      }
      return undefined;
    });

    render(<App />);
    expect(await screen.findByText("Valide")).toBeInTheDocument();
    expect(screen.getByText(/Conforme au sujet/)).toBeInTheDocument();
    expect(screen.getByText(/Distances BFS référence/)).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Case \(/ })).toHaveLength(25);

    fireEvent.click(screen.getByTestId("config-cell-0-0"));
    await waitFor(() => {
      const validateCalls = calls.filter(
        (call) => call.method === "POST" && call.url === "/api/v1/config/validate",
      );
      const last = validateCalls[validateCalls.length - 1];
      const body = last?.body as ConfigPayload;
      expect(body.grille.murs).toContainEqual([0, 0]);
    });
  });

  it("affiche les erreurs serveur de configuration", async () => {
    installMockFetch((url, init) => {
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url === "/api/v1/config/preset") {
        return { body: preset };
      }
      if (method === "POST" && url === "/api/v1/config/validate") {
        return {
          body: {
            mode: "strict",
            valid: false,
            subject_compliant: false,
            errors: [
              {
                code: "trop_de_murs",
                champ: "grille.murs",
                message: "Le mode strict impose exactement 3 murs.",
              },
            ],
            warnings: [],
            reference_distances: [7, 7],
            variant_distances: [8, 8],
          },
        };
      }
      return undefined;
    });

    render(<App />);
    expect(await screen.findByText(/Le mode strict impose exactement 3 murs/)).toBeInTheDocument();
    expect(screen.getByText("Invalide")).toBeInTheDocument();
  });

  it("lance des runs, suit la progression et annule", async () => {
    let cancelled = false;
    const created = runDetail({
      status: "en cours",
      progress: { episodes_done: 0, episodes_total: 1500, percent: 0 },
    });
    const { calls } = installMockFetch((url, init) => {
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url === "/api/v1/config/preset") return { body: preset };
      if (method === "POST" && url === "/api/v1/config/validate") {
        return { body: validation };
      }
      if (method === "POST" && url === "/api/v1/runs") {
        return { status: 201, body: { runs: [created] } };
      }
      if (method === "GET" && url.startsWith("/api/v1/runs?")) {
        return { body: { items: [], total: 0, limit: 100, offset: 0 } };
      }
      if (method === "GET" && url === "/api/v1/runs/run1") {
        return {
          body: {
            ...created,
            status: cancelled ? "annulé" : "en cours",
            progress: { episodes_done: 150, episodes_total: 1500, percent: 10 },
          },
        };
      }
      if (method === "POST" && url === "/api/v1/runs/run1/cancel") {
        cancelled = true;
        return { body: { ...created, status: "annulé" } };
      }
      return undefined;
    });

    render(<App />);
    await screen.findByText("Valide");
    fireEvent.click(screen.getByRole("button", { name: "Entraînement" }));
    fireEvent.click(await screen.findByRole("button", { name: "Lancer les runs" }));

    await waitFor(() => {
      const post = calls.find(
        (call) => call.method === "POST" && call.url === "/api/v1/runs",
      );
      expect(post).toBeDefined();
      const body = post?.body as {
        training: { episodes: number; modes_exploration: string[]; graines_evaluation: number[] };
      };
      expect(body.training.episodes).toBe(1500);
      expect(body.training.modes_exploration).toEqual(["fixe", "decroissant"]);
      expect(body.training.graines_evaluation).toHaveLength(100);
    });

    expect(await screen.findByText("essai")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByText(/150\/1500 épisodes/)).toBeInTheDocument(),
    );
    fireEvent.click(screen.getByRole("button", { name: "Annuler" }));
    await waitFor(() => {
      expect(
        calls.some(
          (call) =>
            call.method === "POST" && call.url === "/api/v1/runs/run1/cancel",
        ),
      ).toBe(true);
    });
    expect(await screen.findAllByText("annulé")).not.toHaveLength(0);
  });

  it("liste, consulte les métriques et exporte un run", async () => {
    const summary = runDetail();
    const { calls } = installMockFetch((url, init) => {
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url === "/api/v1/config/preset") return { body: preset };
      if (method === "POST" && url === "/api/v1/config/validate") {
        return { body: validation };
      }
      if (method === "GET" && url.startsWith("/api/v1/runs?")) {
        return { body: { items: [summary], total: 1, limit: 10, offset: 0 } };
      }
      if (method === "GET" && url === "/api/v1/runs/run1") return { body: summary };
      if (method === "GET" && url === "/api/v1/runs/run1/metrics") {
        return { body: metrics };
      }
      if (method === "GET" && url.startsWith("/api/v1/runs/run1/policy")) {
        return { body: policyResponse(0) };
      }
      return undefined;
    });

    render(<App />);
    await screen.findByText("Valide");
    fireEvent.click(screen.getByRole("button", { name: "Historique & analyse" }));
    fireEvent.click(await screen.findByRole("button", { name: "Consulter" }));

    expect(await screen.findByText("Taux de réussite (moyenne mobile)")).toBeInTheDocument();
    expect(screen.getByText("Récompense cumulée (moyenne mobile)")).toBeInTheDocument();
    expect(screen.getAllByText("reference").length).toBeGreaterThan(0);
    expect(screen.getByText("6.50")).toBeInTheDocument();
    const journalLink = screen.getByRole("link", {
      name: "Journal de transitions (CSV)",
    });
    expect(journalLink).toHaveAttribute(
      "href",
      "/api/v1/runs/run1/export?format=csv&artifact=journal",
    );
    const jsonLink = screen.getByRole("link", { name: "Export JSON" });
    expect(jsonLink).toHaveAttribute("href", "/api/v1/runs/run1/export?format=json");

    fireEvent.click(
      screen.getByRole("button", { name: "Voir la politique et le rejeu" }),
    );
    await waitFor(() => {
      expect(
        calls.some((call) => call.url.startsWith("/api/v1/runs/run1/policy")),
      ).toBe(true);
    });
  });

  it("affiche la politique et rejoue une trajectoire pas à pas", async () => {
    const summary = runDetail();
    const { calls } = installMockFetch((url, init) => {
      const method = (init?.method ?? "GET").toUpperCase();
      if (method === "GET" && url === "/api/v1/config/preset") return { body: preset };
      if (method === "POST" && url === "/api/v1/config/validate") {
        return { body: validation };
      }
      if (method === "GET" && url.startsWith("/api/v1/runs?status=termin")) {
        return { body: { items: [summary], total: 1, limit: 100, offset: 0 } };
      }
      if (method === "GET" && url === "/api/v1/runs/run1/policy") {
        return { body: policyResponse(0) };
      }
      if (method === "GET" && url === "/api/v1/runs/run1/policy?counter=1") {
        return { body: policyResponse(1) };
      }
      if (method === "GET" && url.startsWith("/api/v1/runs/run1/trajectory")) {
        return { body: trajectory };
      }
      return undefined;
    });

    render(<App />);
    await screen.findByText("Valide");
    fireEvent.click(screen.getByRole("button", { name: "Politique & rejeu" }));

    expect(await screen.findByText(/2 états visités · 2 états non visités/)).toBeInTheDocument();
    expect(screen.getAllByTestId(/policy-cell-/)).toHaveLength(25);
    fireEvent.click(screen.getByRole("button", { name: "compteur 1" }));
    await waitFor(() => {
      expect(
        calls.some((call) => call.url === "/api/v1/runs/run1/policy?counter=1"),
      ).toBe(true);
    });

    fireEvent.click(screen.getByRole("button", { name: "Rejouer" }));
    expect(await screen.findByTestId("trajectory-progress")).toHaveTextContent("Étape 0 / 2");
    expect(screen.getByText("Réussite")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Pas suivant" }));
    expect(screen.getByTestId("trajectory-progress")).toHaveTextContent("Étape 1 / 2");
    expect(screen.getAllByText("-1").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "Pas suivant" }));
    expect(screen.getByTestId("trajectory-progress")).toHaveTextContent("Étape 2 / 2");
    expect(screen.getAllByText("19").length).toBeGreaterThan(0);
    expect(screen.getByText("transfert A → B")).toBeInTheDocument();
    expect(screen.getAllByText("terminé").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "Pas précédent" }));
    expect(screen.getByTestId("trajectory-progress")).toHaveTextContent("Étape 1 / 2");
  });
});
