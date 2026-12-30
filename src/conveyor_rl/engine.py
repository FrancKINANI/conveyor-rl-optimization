"""Point d'import unique du moteur RL partagé pour le laboratoire.

Le laboratoire (backend FastAPI, jobs, persistance) importe exclusivement ce
module. Les règles de transition, d'environnement, de Q-learning, d'évaluation
et de BFS restent dans les modules historiques de ``conveyor_rl`` : ce fichier
ne fait que les réexporter.
"""

from __future__ import annotations

from .agent import (
    MODES as EXPLORATION_MODES,
    create_q_table,
    epsilon_at,
    epsilon_greedy_action,
    greedy_action,
    greedy_actions,
    update_q,
)
from .config import (
    Config,
    CounterConfig,
    EpisodeConfig,
    EvaluationConfig,
    GridConfig,
    QLearningConfig,
    RewardsConfig,
    load_config,
)
from .environment import ConveyorGridEnv
from .evaluation import (
    POLICIES,
    EvaluationEpisode,
    EvaluationTransition,
    evaluate_policy,
    replay_episode,
    scenario_name,
    summarize,
)
from .lab_config import (
    ACTIONS,
    DEFAULT_MODE,
    GRID_SIZE,
    LabValidationResult,
    ValidationIssue,
    config_to_raw,
    lab_config_from_raw,
    subject_preset,
    validate_lab_config,
)
from .state import (
    decode_position,
    decode_state,
    encode_position,
    encode_state,
    get_state_space_size,
)
from .training import (
    JOURNAL_COLUMNS,
    EpisodeMetric,
    TrainingCancelled,
    TrainingResult,
    TransitionRecord,
    train_q,
    validate_transition_journal,
    write_transition_journal,
)
from .transition import TransitionResult, transition
from .validation import bfs_distances, shortest_distance_to_depot

ENGINE_VERSION = "0.1.0"

__all__ = [
    "ACTIONS",
    "ConveyorGridEnv",
    "Config",
    "CounterConfig",
    "DEFAULT_MODE",
    "ENGINE_VERSION",
    "EXPLORATION_MODES",
    "EpisodeConfig",
    "EpisodeMetric",
    "EvaluationConfig",
    "EvaluationEpisode",
    "EvaluationTransition",
    "GRID_SIZE",
    "GridConfig",
    "JOURNAL_COLUMNS",
    "LabValidationResult",
    "POLICIES",
    "QLearningConfig",
    "RewardsConfig",
    "TrainingCancelled",
    "TrainingResult",
    "TransitionRecord",
    "TransitionResult",
    "ValidationIssue",
    "bfs_distances",
    "config_to_raw",
    "create_q_table",
    "decode_position",
    "decode_state",
    "encode_position",
    "encode_state",
    "epsilon_at",
    "epsilon_greedy_action",
    "evaluate_policy",
    "get_state_space_size",
    "greedy_action",
    "greedy_actions",
    "lab_config_from_raw",
    "load_config",
    "replay_episode",
    "scenario_name",
    "shortest_distance_to_depot",
    "subject_preset",
    "summarize",
    "train_q",
    "transition",
    "update_q",
    "validate_lab_config",
    "validate_transition_journal",
    "write_transition_journal",
]
