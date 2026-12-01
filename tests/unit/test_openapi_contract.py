"""New tool (OpenAPI): the written spec must match the real Flask routes.

If someone adds or renames an endpoint without updating docs/openapi.yaml
(or the reverse), CI fails. This is how the spec is *used*, not just shown.
"""
import re
from datetime import datetime
from pathlib import Path

import pytest
import yaml

from app import create_app

SPEC = yaml.safe_load(
    (Path(__file__).resolve().parents[2] / "docs" / "openapi.yaml").read_text())
HTTP = {"get", "post", "put", "patch", "delete"}


@pytest.fixture
def app():
    return create_app(":memory:", clock=lambda: datetime(2026, 12, 1, 8, 0))


def _flask_routes(app):
    found = set()
    for rule in app.url_map.iter_rules():
        if not (rule.rule.startswith("/api") or rule.rule == "/health"):
            continue
        path = re.sub(r"<(?:\w+:)?\w+>", "{id}", rule.rule)
        for method in rule.methods & {m.upper() for m in HTTP}:
            found.add((method.lower(), path))
    return found


def _spec_routes():
    return {(m, p) for p, ops in SPEC["paths"].items() for m in ops if m in HTTP}


def test_every_route_is_documented(app):
    missing = _flask_routes(app) - _spec_routes()
    assert not missing, f"undocumented endpoints: {sorted(missing)}"


def test_every_documented_route_exists(app):
    ghosts = _spec_routes() - _flask_routes(app)
    assert not ghosts, f"documented but not implemented: {sorted(ghosts)}"


@pytest.mark.parametrize("schema", ["Patient", "Doctor", "Appointment", "Invoice"])
def test_real_responses_contain_all_required_fields(app, schema):
    c = app.test_client()
    p = c.post("/api/patients", json={"name": "R", "phone": "01712345678", "age": 30,
                                      "email": "r@e.com"}).get_json()
    d = c.post("/api/doctors", json={"name": "F", "specialty": "S", "fee": 500}).get_json()
    a = c.post("/api/appointments", json={"patient_id": p["id"], "doctor_id": d["id"],
                                          "start": "2026-12-02T10:00"}).get_json()
    c.post(f"/api/appointments/{a['id']}/complete")
    inv = c.post(f"/api/appointments/{a['id']}/invoice").get_json()
    body = {"Patient": p, "Doctor": d, "Appointment": a, "Invoice": inv}[schema]
    required = set(SPEC["components"]["schemas"][schema]["required"])
    assert required <= set(body), f"{schema} response lacks {required - set(body)}"


def test_spec_and_docs_page_are_served(app):
    c = app.test_client()
    assert "Clinic Care API" in c.get("/openapi.yaml").get_data(as_text=True)
    assert "swagger-ui" in c.get("/docs").get_data(as_text=True)
