from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_healthz_responde_alive():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "alive"}


def test_readyz_responde_ready():
    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json() == {"status": "ready"}


def test_api_time_traz_os_metadados():
    r = client.get("/api/time")
    assert r.status_code == 200
    body = r.json()
    for campo in ("time", "timezone", "cloud", "cluster", "pod", "version", "color"):
        assert campo in body


def test_pagina_inicial_carrega():
    r = client.get("/")
    assert r.status_code == 200
    assert "ClockOps" in r.text


def test_chaos_100_por_cento_sempre_falha(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 1.0)
    r = client.get("/api/time")
    assert r.status_code == 500
    assert r.json()["error"] == "simulated chaos failure"


def test_healthcheck_ignora_o_chaos(monkeypatch):
    monkeypatch.setattr(main, "ERROR_RATE", 1.0)
    assert client.get("/healthz").status_code == 200