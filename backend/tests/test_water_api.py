"""Suv API sinovi: rollar, Data Firewall va qayta taqsimlash saqlanishi. Vaqtinchalik bazada (conftest.py), agro.db tegilmaydi.
Open-Meteo o'rniga sun'iy iqlim: Qibray quruq (qizil), qolganlari nam (yashil) — Qibray bilan bir kanal tizimida."""
import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import now_tashkent
from app.services import water


def fake_climate(_db, districts, period="live"):
    today = now_tashkent().date()
    out = {}
    for d in districts:
        dry = d.name.startswith("Qibray")
        days = [{"date": (today + timedelta(days=i - 7)).isoformat(), "et0": 6.0, "rain": 0, "t_min": 20, "t_max": 38}
                for i in range(14)]
        out[d.id] = {"days": days, "soil": {"m0_7": 0.10 if dry else 0.35, "m7_28": 0.10 if dry else 0.35},
                     "updated_at": "2026-12-17T10:00", "stale": False,
                     "today": days[7]["date"] if period == "july" else None}
    return out


@pytest.fixture(scope="module")
def client():
    from app import seed
    from app.db import DB_PATH
    from app.main import app
    assert "agro-test-" in str(DB_PATH), "Sinov haqiqiy bazada ishlamasligi kerak!"  # seed bazani tozalaydi
    seed.seed()
    original = water.load_climate
    water.load_climate = fake_climate
    with TestClient(app) as c:
        yield c
    water.load_climate = original


def login(client, email):
    r = client.post("/api/auth/staff-login", json={"email": email, "password": "Demo2026!"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_roles(client):
    assert client.get("/api/republic/water").status_code == 401
    assert client.get("/api/republic/water", headers=login(client, "qibray@agro.demo")).status_code == 403
    assert client.get("/api/district/water", headers=login(client, "republic@agro.demo")).status_code == 403


def test_recommendation_flow_and_same_canal(client):
    h = login(client, "republic@agro.demo")
    data = client.get("/api/republic/water", headers=h).json()
    assert data["kpi"]["red_count"] >= 1 and data["recommendations"]
    by_id = {d["id"]: d for d in data["districts"]}
    for r in data["recommendations"]:
        a, b = by_id[r["from_id"]], by_id[r["to_id"]]
        assert a["canal_system"] == b["canal_system"] and a["basin"] == b["basin"]
        assert a["status"] == "green" and b["status"] == "red" and r["volume_m3_day"] > 0
    rec = data["recommendations"][0]
    sent = client.post("/api/republic/water/recommendations", json={"from_id": rec["from_id"], "to_id": rec["to_id"]}, headers=h)
    assert sent.json()["status"] == "sent"
    other = next(d["id"] for d in data["districts"] if d["basin"] != by_id[rec["to_id"]]["basin"])
    assert client.post("/api/republic/water/recommendations", json={"from_id": other, "to_id": rec["to_id"]}, headers=h).status_code == 400
    rid = sent.json()["id"]
    assert client.patch(f"/api/republic/water/recommendations/{rid}", json={"status": "done"}, headers=h).json()["status"] == "done"


def test_july_period_api(client):
    h = login(client, "republic@agro.demo")
    data = client.get("/api/republic/water?period=july", headers=h).json()
    assert data["period"] == "july" and data["history_note"] == "Tarixiy ma'lumot: 15-21 iyul 2026, Open-Meteo arxivi"
    assert all(r["status"] == "new" and r["id"] is None for r in data["recommendations"])  # tarixiy tavsiya saqlanmaydi
    d = client.get("/api/district/water?period=july", headers=login(client, "qibray@agro.demo")).json()
    assert d["period"] == "july" and d["message"] is None
    assert client.get("/api/republic/water?period=bad", headers=h).status_code == 422


def test_modes(client):
    h = login(client, "republic@agro.demo")
    natural = client.get("/api/republic/water?mode=natural", headers=h).json()
    canal = client.get("/api/republic/water?mode=canal", headers=h).json()
    assert natural["recommendations"] == [] and canal["canal_note"].startswith("demo limit")
    d = canal["districts"][0]
    assert {"index_natural", "index_canal", "canal_limit_m3_day"} <= set(d)
    assert client.get("/api/republic/water?mode=bad", headers=h).status_code == 422


def test_data_firewall(client):
    blob = json.dumps([client.get("/api/republic/water", headers=login(client, "republic@agro.demo")).json(),
                       client.get("/api/district/water", headers=login(client, "qibray@agro.demo")).json()]).lower()
    for key in ("finance", "cost_uzs", "raw_text", "salary", "full_name", "farm_name", "phone", "worker", "amount_uzs"):
        assert key not in blob
