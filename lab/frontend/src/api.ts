/** Client HTTP unique du laboratoire : toutes les requêtes passent par `/api/v1`. */

import type {
  ApiErrorBody,
  ApiErrorItem,
  ConfigPayload,
  ConfigValidationResponse,
  ExportArtifact,
  ExportFormat,
  Mode,
  RunCreateRequest,
  RunCreateResponse,
  RunDetail,
  RunExportResponse,
  RunListResponse,
  RunMetricsResponse,
  RunPolicyResponse,
  RunStatus,
  RunSummary,
  RunTrajectoryResponse,
} from "./types";

export const API_PREFIX = "/api/v1";

export class ApiError extends Error {
  readonly status: number;
  readonly errors: ApiErrorItem[];

  constructor(status: number, errors: ApiErrorItem[]) {
    super(errors.map((item) => item.message).join(" ") || `Erreur HTTP ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
  }
}

function errorItems(body: unknown): ApiErrorItem[] {
  if (
    typeof body === "object" &&
    body !== null &&
    "errors" in body &&
    Array.isArray((body as ApiErrorBody).errors)
  ) {
    return (body as ApiErrorBody).errors;
  }
  return [{ code: "erreur_inconnue", champ: "", message: "Erreur serveur inattendue." }];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_PREFIX}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!response.ok) {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      body = null;
    }
    throw new ApiError(response.status, errorItems(body));
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export interface RunFilters {
  status?: RunStatus | "";
  mode?: Mode | "";
  exploration_mode?: string;
  seed?: string;
  subject_compliant?: string;
  limit?: number;
  offset?: number;
}

export const api = {
  getPreset(): Promise<ConfigPayload> {
    return request<ConfigPayload>("/config/preset");
  },

  validateConfig(config: ConfigPayload): Promise<ConfigValidationResponse> {
    return request<ConfigValidationResponse>("/config/validate", {
      method: "POST",
      body: JSON.stringify(config),
    });
  },

  createRuns(payload: RunCreateRequest): Promise<RunCreateResponse> {
    return request<RunCreateResponse>("/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listRuns(filters: RunFilters = {}): Promise<RunListResponse> {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(filters)) {
      if (value !== undefined && value !== "") {
        params.set(key, String(value));
      }
    }
    const query = params.toString();
    return request<RunListResponse>(`/runs${query ? `?${query}` : ""}`);
  },

  getRun(runId: string): Promise<RunDetail> {
    return request<RunDetail>(`/runs/${encodeURIComponent(runId)}`);
  },

  cancelRun(runId: string): Promise<RunDetail> {
    return request<RunDetail>(`/runs/${encodeURIComponent(runId)}/cancel`, {
      method: "POST",
    });
  },

  deleteRun(runId: string): Promise<void> {
    return request<void>(`/runs/${encodeURIComponent(runId)}`, { method: "DELETE" });
  },

  getMetrics(runId: string): Promise<RunMetricsResponse> {
    return request<RunMetricsResponse>(`/runs/${encodeURIComponent(runId)}/metrics`);
  },

  getPolicy(runId: string, counter?: number): Promise<RunPolicyResponse> {
    const query = counter === undefined ? "" : `?counter=${counter}`;
    return request<RunPolicyResponse>(
      `/runs/${encodeURIComponent(runId)}/policy${query}`,
    );
  },

  getTrajectory(
    runId: string,
    options: {
      scenario?: "reference" | "variante";
      policy?: "apprise" | "aleatoire";
      evaluation_seed?: number;
      start_index?: number;
    } = {},
  ): Promise<RunTrajectoryResponse> {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(options)) {
      if (value !== undefined) {
        params.set(key, String(value));
      }
    }
    const query = params.toString();
    return request<RunTrajectoryResponse>(
      `/runs/${encodeURIComponent(runId)}/trajectory${query ? `?${query}` : ""}`,
    );
  },

  getExport(runId: string): Promise<RunExportResponse> {
    return request<RunExportResponse>(`/runs/${encodeURIComponent(runId)}/export`);
  },

  exportUrl(runId: string, format: ExportFormat, artifact?: ExportArtifact): string {
    const params = new URLSearchParams({ format });
    if (artifact) {
      params.set("artifact", artifact);
    }
    return `${API_PREFIX}/runs/${encodeURIComponent(runId)}/export?${params.toString()}`;
  },
};

export function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)} %`;
}

export function summarizeRun(run: RunSummary): string {
  return `${run.name} — ${run.status} (${run.progress.percent.toFixed(0)} %)`;
}
