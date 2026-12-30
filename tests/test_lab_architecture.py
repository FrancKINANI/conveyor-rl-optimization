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


def _frontend_sources() -> list[Path]:
    frontend_dir = LAB_DIR / "frontend" / "src"
    return [
        path
        for path in sorted(frontend_dir.rglob("*"))
        if path.suffix in {".ts", ".tsx"}
        and ".test." not in path.name
        and "test" not in path.parts
    ]


def test_frontend_consumes_api_only_and_does_not_reimplement_engine_rules():
    import re

    frontend_dir = LAB_DIR / "frontend"
    assert (frontend_dir / "package.json").is_file()
    assert (frontend_dir / "vite.config.ts").is_file()
    sources = _frontend_sources()
    assert sources, "le frontend React doit contenir des sources TypeScript."

    forbidden = "|".join(sorted(FORBIDDEN_DEFINITIONS))
    declaration = re.compile(
        rf"\b(?:function|const|let|var)\s+(?:{forbidden})\b"
    )
    api_client = frontend_dir / "src" / "api.ts"
    api_text = api_client.read_text(encoding="utf-8")
    assert 'API_PREFIX = "/api/v1"' in api_text
    assert "fetch(" in api_text

    for path in sources:
        text = path.read_text(encoding="utf-8")
        assert "conveyor_rl" not in text, (
            f"{path} ne doit pas référencer le moteur Python."
        )
        assert not declaration.search(text), (
            f"{path} semble réimplémenter une règle du moteur."
        )
        if path != api_client:
            assert "fetch(" not in text, (
                f"{path} doit passer par le client api.ts."
            )
            if path.name != "types.ts":
                assert not re.search(r"""["'`]/api/v1""", text), (
                    f"{path} ne doit pas coder en dur les routes API."
                )

    app_text = (frontend_dir / "src" / "App.tsx").read_text(encoding="utf-8")
    for view in ("ConfigView", "TrainingView", "HistoryView", "PolicyView"):
        assert view in app_text, f"App.tsx doit intégrer la vue {view}."
    for view_file in (
        "ConfigView.tsx",
        "TrainingView.tsx",
        "HistoryView.tsx",
        "PolicyView.tsx",
    ):
        assert (frontend_dir / "src" / "views" / view_file).is_file()


def test_lab_docker_recipe_is_local_persistent_and_api_only():
    compose = (LAB_DIR / "docker-compose.yml").read_text(encoding="utf-8")
    assert "127.0.0.1:8000:8000" in compose
    assert "127.0.0.1:8080:80" in compose
    assert "lab-data:/app/lab/data" in compose
    assert "lab-data:" in compose

    backend_dockerfile = (LAB_DIR / "backend" / "Dockerfile").read_text(
        encoding="utf-8"
    )
    assert "uvicorn" in backend_dockerfile and "app.main:app" in backend_dockerfile
    assert "USER lab" in backend_dockerfile
    assert "LAB_DATA_DIR=/app/lab/data" in backend_dockerfile

    frontend_dir = LAB_DIR / "frontend"
    frontend_dockerfile = (frontend_dir / "Dockerfile").read_text(encoding="utf-8")
    assert "npm run build" in frontend_dockerfile
    nginx = (frontend_dir / "nginx.conf").read_text(encoding="utf-8")
    assert "proxy_pass http://backend:8000" in nginx
    assert "location /api/" in nginx

    smoke = (LAB_DIR / "scripts" / "smoke_test.py").read_text(encoding="utf-8")
    for route in (
        "/api/v1/config/preset",
        "/api/v1/config/validate",
        "/api/v1/runs",
        "/metrics",
        "/policy",
        "/trajectory",
        "/export",
    ):
        assert route in smoke
