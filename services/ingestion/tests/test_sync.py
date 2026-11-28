"""/sync against the real mock app, wired through an in-process httpx transport."""
import importlib.util
import sys

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config, main
from tests.conftest import ROOT

H = {"X-Webhook-Token": config.WEBHOOK_TOKEN}


@pytest.fixture
def mock_app():
    # Both services use a top-level `app` package; load the mock under another name.
    pkg = ROOT / "services/mock_lightspeed/app"
    spec = importlib.util.spec_from_file_location(
        "mockls", pkg / "__init__.py", submodule_search_locations=[str(pkg)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules["mockls"] = mod
    spec.loader.exec_module(mod)
    return importlib.import_module("mockls.main").app


def test_sync_publishes_all_bookings(mock_app, monkeypatch):
    real_client = httpx.Client
    mock = TestClient(mock_app)

    def fake_client(*a, base_url=None, headers=None, timeout=None, **kw):
        c = real_client(transport=httpx.MockTransport(
            lambda req: httpx.Response(
                (r := mock.get(req.url.path, params=dict(req.url.params), headers=dict(req.headers))).status_code,
                json=r.json())),
            base_url="http://mock", headers=headers)
        return c

    monkeypatch.setattr(main.httpx, "Client", fake_client)
    with TestClient(main.app) as client:
        r = client.post("/sync?kind=bookings", headers=H)
        assert r.status_code == 200
        assert r.json() == {"kind": "bookings", "published": 120, "invalid": 0}
        assert len(main.app.state.publisher.messages) == 120
