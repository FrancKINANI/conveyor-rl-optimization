"""Garde-fous d'architecture P7 : le laboratoire ne copie pas le moteur."""

from __future__ import annotations

import ast
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1] / "lab"

FORBIDDEN_DEFINITIONS = {
    "ConveyorGridEnv",
    "bfs_distances",
    "create_q_table",
    "decode_state",
    "encode_state",
    "epsilon_at",
    "epsilon_greedy_action",
    "evaluate_policy",
    "greedy_action",
    "shortest_distance_to_depot",
    "train_q",
    "transition",
    "update_q",
    "validate_lab_config",
}


def test_lab_directory_exists_and_documents_shared_engine():
    assert LAB_DIR.is_dir()
    readme = (LAB_DIR / "README.md").read_text(encoding="utf-8")
    assert "conveyor_rl.engine" in readme


def test_lab_python_files_do_not_duplicate_engine_rules():
    for path in LAB_DIR.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                assert node.name not in FORBIDDEN_DEFINITIONS, (
                    f"{path} redéfinit {node.name} : utiliser conveyor_rl.engine."
                )


def test_lab_python_files_import_engine_through_single_facade():
    for path in LAB_DIR.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith("conveyor_rl."):
                    assert node.module == "conveyor_rl.engine", (
                        f"{path} importe {node.module} : passer par conveyor_rl.engine."
                    )
                elif node.module == "conveyor_rl":
                    names = {alias.name for alias in node.names}
                    assert names <= {"engine"}, (
                        f"{path} importe {sorted(names)} : passer par conveyor_rl.engine."
                    )


def _imported_modules(tree: ast.AST) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def test_backend_layers_are_independent_of_http_framework():
    backend_dir = LAB_DIR / "backend" / "app"
    expected_components = {
        "repository.py": "RunRepository",
        "execution.py": "RunExecutionService",
        "jobs.py": "JobManager",
        "results.py": "RunResultService",
        "service.py": "RunService",
    }
    for filename, class_name in expected_components.items():
        path = backend_dir / filename
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        classes = {
            node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef)
        }
        assert class_name in classes, f"{filename} doit définir {class_name}"
        for module in _imported_modules(tree):
            assert module != "fastapi" and not module.startswith("fastapi."), (
                f"{filename} ne doit pas dépendre de FastAPI."
            )
            assert module != "starlette" and not module.startswith("starlette."), (
                f"{filename} ne doit pas dépendre de Starlette."
            )
            assert module != "app.main", (
                f"{filename} ne doit pas dépendre des routes HTTP."
            )

    main_path = backend_dir / "main.py"
    main_tree = ast.parse(
        main_path.read_text(encoding="utf-8"), filename=str(main_path)
    )
    main_modules = _imported_modules(main_tree)
    assert not any(
        module == "conveyor_rl" or module.startswith("conveyor_rl.")
        for module in main_modules
    ), "main.py doit orchestrer les services, pas appeler le moteur directement."
    for expected in ("app.jobs", "app.repository", "app.results", "app.service"):
        assert expected in main_modules
