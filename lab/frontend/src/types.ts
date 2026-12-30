/** Types du contrat API `/api/v1` (miroir des schémas Pydantic du backend). */

export type Mode = "strict" | "libre";
export type RunStatus = "en attente" | "en cours" | "terminé" | "échoué" | "annulé";
export type ExplorationMode = "fixe" | "decroissant";
export type ExportFormat = "json" | "csv";
export type ExportArtifact = "journal" | "episodes" | "evaluation" | "evaluation_episodes";

export interface GridPayload {
  n: number;
  murs: [number, number][];
  A: [number, number];
  B: [number, number];
  depot: [number, number];
  departs: [number, number][];
}

export interface CounterPayload {
  max: number;
  initial: number;
  reset_initial: number;
  reset_variante: number;
}

export interface RewardsPayload {
  pas: number;
  bloque: number;
  reussite: number;
  echec: number;
  convention: string;
}

export interface EpisodePayload {
  max_pas: number;
}

export interface ConfigPayload {
  mode: Mode;
  grille: GridPayload;
  actions: string[];
  compteur: CounterPayload;
  recompenses: RewardsPayload;
  episode: EpisodePayload;
}

export interface ValidationIssue {
  code: string;
  champ: string;
  message: string;
}

export interface ConfigValidationResponse {
  mode: string;
  valid: boolean;
  subject_compliant: boolean;
  errors: ValidationIssue[];
  warnings: ValidationIssue[];
  reference_distances: (number | null)[];
  variant_distances: (number | null)[];
}

export interface TrainingPayload {
  alpha: number;
  gamma: number;
  episodes: number;
  modes_exploration: ExplorationMode[];
  graines_entrainement: number[];
  eps_fixe: number;
  eps_debut: number;
  eps_fin: number;
  graines_evaluation: number[];
}

export interface RunCreateRequest {
  config: ConfigPayload;
  training: TrainingPayload;
  nom?: string | null;
}

export interface RunProgress {
  episodes_done: number;
  episodes_total: number;
  percent: number;
}

export interface RunSummary {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  status: RunStatus;
  mode: Mode;
  subject_compliant: boolean;
  exploration_mode: ExplorationMode;
  seed: number;
  engine_version: string;
  progress: RunProgress;
  error: string | null;
}

export interface RunDetail extends RunSummary {
  config: ConfigPayload;
  validation: ConfigValidationResponse;
  training: TrainingPayload;
}

export interface RunCreateResponse {
  runs: RunDetail[];
}

export interface RunListResponse {
  items: RunSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface TrainingEpisode {
  episode: number;
  epsilon: number;
  total_reward: number;
  length: number;
  success: boolean;
  terminated: boolean;
  truncated: boolean;
}

export interface TrainingMetrics {
  episodes_count: number;
  episodes: TrainingEpisode[];
  moving_average_window: number;
  moving_average_success_rate: number[];
  moving_average_return: number[];
  final_window: number;
  final_success_rate: number;
  final_mean_return: number;
}

export interface EvaluationSummary {
  episodes: number;
  success_rate: number;
  mean_return: number;
  mean_steps_success: number | null;
  truncation_rate: number;
}

export interface EvaluationScenario {
  reset_value: number;
  policies: Record<string, EvaluationSummary>;
}

export interface EvaluationMetrics {
  training_seed: number;
  seeds: number[];
  scenarios: Record<string, EvaluationScenario>;
}

export interface RunMetricsResponse {
  run_id: string;
  training: TrainingMetrics;
  evaluation: EvaluationMetrics;
  visited_states: number[];
}

export interface PolicyCell {
  x: number;
  y: number;
  state: number;
  kind: string;
  visited: boolean;
  q_values: number[];
  greedy_actions: number[];
  greedy_action_names: string[];
}

export interface RunPolicyResponse {
  run_id: string;
  counter: number;
  counter_max: number;
  actions: string[];
  grid: GridPayload;
  cells: PolicyCell[];
  visited_states: number[];
  unvisited_states: number[];
}

export interface TrajectoryStep {
  step: number;
  state: number;
  x: number;
  y: number;
  counter: number;
  action: number;
  action_name: string;
  reward: number;
  next_state: number;
  next_x: number;
  next_y: number;
  next_counter: number;
  terminated: boolean;
  truncated: boolean;
  blocked: boolean;
  transferred: boolean;
}

export interface RunTrajectoryResponse {
  run_id: string;
  scenario: string;
  reset_value: number;
  requested_policy: string;
  policy: string;
  training_seed: number;
  evaluation_seed: number;
  start_index: number;
  starts: [number, number][];
  success: boolean;
  total_reward: number;
  length: number;
  terminated: boolean;
  truncated: boolean;
  transitions: TrajectoryStep[];
}

export interface RunExportResponse {
  run_id: string;
  name: string;
  created_at: string;
  engine_version: string;
  config: ConfigPayload;
  validation: ConfigValidationResponse;
  training: TrainingPayload & { exploration_mode: ExplorationMode; seed: number };
  metrics: RunMetricsResponse;
  q_table: number[][];
}

export interface ApiErrorItem {
  code: string;
  champ: string;
  message: string;
}

export interface ApiErrorBody {
  errors: ApiErrorItem[];
}
