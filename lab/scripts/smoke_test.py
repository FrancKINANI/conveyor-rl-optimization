"""Test de fumée E2E du laboratoire (stdlib uniquement).

Cible par défaut : le frontend servi par Docker Compose sur
``http://127.0.0.1:8080`` (qui relaie ``/api`` vers le backend). Exemple :

    python lab/scripts/smoke_test.py
    python lab/scripts/smoke_test.py --base-url http://127.0.0.1:5173

Le script vérifie le parcours complet : page HTML, préréglage, validation,
création d'un run, polling, métriques, politique, trajectoire, exports JSON/CSV
et suppression.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def _request(
    base_url: str,
    method: str,
    path: str,
    payload: dict | None = None,
    *,
    expect_json: bool = True,
) -> tuple[int, object]:
    url = f"{base_url.rstrip('/')}{path}"
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
            body = response.read()
    except urllib.error.HTTPError as exc:  # pragma: no cover - signalé en sortie
        status = exc.code
        body = exc.read()
    if not expect_json:
        return status, body.decode("utf-8", errors="replace")
    if not body:
        return status, None
    return status, json.loads(body.decode("utf-8"))


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"ok  {message}")


def run_smoke_test(base_url: str) -> None:
    status, html = _request(base_url, "GET", "/", expect_json=False)
    _check(status == 200 and '<div id="root">' in html, "page frontend servie")

    status, preset = _request(base_url, "GET", "/api/v1/config/preset")
    _check(status == 200 and preset["mode"] == "strict", "préréglage sujet accessible")
    _check(len(preset["grille"]["murs"]) == 3, "préréglage : 3 murs")

    status, validation = _request(
        base_url, "POST", "/api/v1/config/validate", preset
    )
    _check(
        status == 200 and validation["valid"] and validation["subject_compliant"],
        "validation serveur conforme au sujet",
    )

    request_payload = {
        "config": preset,
        "training": {
            "alpha": 0.1,
            "gamma": 0.95,
            "episodes": 5,
            "modes_exploration": ["fixe"],
            "graines_entrainement": [11],
            "eps_fixe": 0.2,
            "eps_debut": 1.0,
            "eps_fin": 0.05,
            "graines_evaluation": [101, 102],
        },
        "nom": "smoke-e2e",
    }
    status, created = _request(base_url, "POST", "/api/v1/runs", request_payload)
    _check(status == 201 and len(created["runs"]) == 1, "création d'un run")
    run_id = created["runs"][0]["id"]

    deadline = time.time() + 30
    detail = created["runs"][0]
    while detail["status"] not in ("terminé", "échoué", "annulé"):
        if time.time() > deadline:
            raise AssertionError("le run n'a pas terminé dans le délai imparti")
        time.sleep(0.2)
        status, detail = _request(base_url, "GET", f"/api/v1/runs/{run_id}")
        _check(status == 200, "polling du run")
    _check(detail["status"] == "terminé", "run terminé")
    _check(detail["progress"]["percent"] == 100.0, "progression à 100 %")

    status, metrics = _request(base_url, "GET", f"/api/v1/runs/{run_id}/metrics")
    _check(
        status == 200 and metrics["training"]["episodes_count"] == 5,
        "métriques consultables",
    )
    _check(
        set(metrics["evaluation"]["scenarios"]) == {"reference", "variante"},
        "scénarios référence et variante présents",
    )

    status, policy = _request(base_url, "GET", f"/api/v1/runs/{run_id}/policy")
    _check(status == 200 and len(policy["cells"]) == 25, "politique 5×5 consultable")

    status, trajectory = _request(
        base_url,
        "GET",
        f"/api/v1/runs/{run_id}/trajectory?scenario=reference&policy=apprise&evaluation_seed=101",
    )
    _check(
        status == 200 and trajectory["evaluation_seed"] == 101,
        "trajectoire rejouable",
    )
    _check(
        trajectory["length"] == len(trajectory["transitions"]),
        "trajectoire cohérente",
    )

    status, exported = _request(base_url, "GET", f"/api/v1/runs/{run_id}/export")
    _check(
        status == 200 and len(exported["q_table"]) == 75,
        "export JSON avec table Q 75×4",
    )
    status, csv_text = _request(
        base_url,
        "GET",
        f"/api/v1/runs/{run_id}/export?format=csv&artifact=journal",
        expect_json=False,
    )
    _check(
        status == 200 and csv_text.splitlines()[0].startswith("run,episode,pas,etat,action"),
        "export CSV du journal",
    )

    status, _ = _request(base_url, "DELETE", f"/api/v1/runs/{run_id}")
    _check(status == 204, "suppression du run")
    status, deleted = _request(base_url, "GET", f"/api/v1/runs/{run_id}")
    _check(
        status == 404 and deleted["errors"][0]["code"] == "run_introuvable",
        "run supprimé introuvable",
    )
    print("Test de fumée E2E réussi.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8080",
        help="URL de base (frontend Docker par défaut).",
    )
    args = parser.parse_args(argv)
    try:
        run_smoke_test(args.base_url)
    except Exception as exc:  # noqa: BLE001 - code de sortie non nul
        print(f"Échec du test de fumée : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
