"""Davlat panellari: raqamlar mosligi, pastdan-yuqoriga va yuqoridan-pastga zanjir, filtr, huquqlar, Data Firewall.
Vaqtinchalik bazada (conftest.py). Gemini ishlatilmaydi (test diagnoz), Telegram — test rejimida (log)."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from app import config
from app.db import SessionLocal, engine
from app.models import Activity, Alert, Diagnosis, District, Farmer, Field, Region
from app.security import FARMER, create_token
from app.services import gemini, telegram
from app.services.ai_schemas import PlantDiagnosis

IMAGE = Path(__file__).parent / "images" / "tomato late blight leaf.jpeg"
FORBIDDEN = {"finance", "cost_uzs", "raw_text", "amount_uzs", "salary", "monthly_salary_uzs", "workers", "price_uzs",
             "unit_price_uzs", "expense", "income", "phone", "telegram_id"}


@pytest.fixture(scope="module")
def client():
    from app import seed
    from app.db import DB_PATH
    from app.main import app
    assert "agro-test-" in str(DB_PATH), "Sinov haqiqiy bazada ishlamasligi kerak!"
    seed.seed()
    config.TELEGRAM_TEST_MODE = True
    gemini.diagnose_plant_localized = lambda *a, **k: PlantDiagnosis(
        is_plant=True, crop="pomidor", disease="fitoftoroz", severity="high", actions=["mis preparati sepish"],
        explanation="Test diagnoz (Gemini'siz)", confidence=0.92)
    with TestClient(app) as c:
        yield c


def staff(client, email):
    r = client.post("/api/auth/staff-login", json={"email": email, "password": "Demo2026!"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def farmer_headers(farmer_id):
    token, _ = create_token({"user_id": farmer_id, "role": FARMER, "farmer_id": farmer_id}, __import__("datetime").timedelta(hours=1))
    return {"Authorization": f"Bearer {token}"}


def sql(query, **params):
    with engine.connect() as conn:
        return conn.execute(text(query), params).scalar()


def qibray_id():
    return sql("SELECT id FROM districts WHERE name = 'Qibray tumani'")


def region_id(name):
    return sql("SELECT id FROM regions WHERE name = :n", n=name)


def keys(obj):
    """JSON ichidagi barcha kalitlar."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys(v)


# ---------- a) Raqamlar mosligi ----------

def test_numbers_match(client):
    rep, tosh = staff(client, "republic@agro.demo"), staff(client, "toshkent.viloyat@agro.demo")
    ov = client.get("/api/gov/overview", headers=rep).json()
    # Respublika KPI = viloyatlar yig'indisi = SQL
    assert ov["kpi"]["farmers"] == sum(r["farmers"] for r in ov["regions"]) == sql("SELECT count(*) FROM farmers")
    assert ov["kpi"]["area_ha"] == pytest.approx(sum(r["area_ha"] for r in ov["regions"]), abs=0.2)
    assert ov["kpi"]["area_ha"] == pytest.approx(sql("SELECT sum(area_ha) FROM fields"), abs=0.2)
    assert ov["kpi"]["diagnoses"] == sum(r["diagnoses"] for r in ov["regions"])
    assert ov["kpi"]["diagnoses"] == sql("SELECT count(*) FROM diagnoses WHERE created_at >= datetime('now','+5 hours','-14 days')")
    # Viloyat KPI = uning tumanlari yig'indisi = SQL
    tid = region_id("Toshkent viloyati")
    rv = client.get("/api/gov/overview", headers=tosh).json()
    assert [r["id"] for r in rv["regions"]] == [tid]
    districts = rv["regions"][0]["districts"]
    assert rv["kpi"]["farmers"] == sum(d["farmers"] for d in districts) == sql(
        "SELECT count(*) FROM farmers f JOIN districts d ON d.id=f.district_id WHERE d.region_id=:r", r=tid)
    assert rv["kpi"]["active"] == sum(d["active"] for d in districts)
    assert rv["kpi"]["alerts"] == sum(d["alerts"] for d in districts)
    # Respublikadagi viloyat qatori = viloyat panelidagi KPI
    row = next(r for r in ov["regions"] if r["id"] == tid)
    assert row["farmers"] == rv["kpi"]["farmers"] and row["active"] == rv["kpi"]["active"]
    # Tuman = uning fermerlari (SQL) = tuman panelidagi "summary"
    q = qibray_id()
    qs = client.get(f"/api/gov/overview?district_id={q}", headers=tosh).json()["kpi"]
    summary = client.get("/api/district/summary", headers=staff(client, "qibray@agro.demo")).json()
    assert qs["farmers"] == summary["farmers"] == sql("SELECT count(*) FROM farmers WHERE district_id=:d", d=q)
    assert qs["active"] == summary["active_farmers"]
    assert qs["diagnoses"] == summary["diagnoses_14d"]
    assert qs["area_ha"] == pytest.approx(summary["total_area_ha"], abs=0.2)
    # Fermerlar statistikasi va hisobotlar ham mos
    far = client.get(f"/api/gov/farmers?district_id={q}", headers=rep).json()["total"]
    assert far["total"] == qs["farmers"] and far["active"] == qs["active"]
    assert far["inactive"] == summary["inactive_farmers"]
    reports = client.get(f"/api/gov/reports?district_id={q}", headers=rep).json()
    assert reports["total"] == sql("SELECT count(*) FROM reports r JOIN farmers f ON f.id=r.farmer_id WHERE f.district_id=:d AND r.status!='draft'", d=q)


# ---------- b) Pastdan yuqoriga ----------

def snapshot(client, path, headers, **extra):
    return client.get(path, headers=headers, params=extra).json()


def test_bottom_up(client):
    rep, tosh, qib = staff(client, "republic@agro.demo"), staff(client, "toshkent.viloyat@agro.demo"), staff(client, "qibray@agro.demo")
    q, tid = qibray_id(), region_id("Toshkent viloyati")
    fid = sql("SELECT id FROM farmers WHERE district_id=:d ORDER BY id LIMIT 1 OFFSET 2", d=q)  # fitoftorozsiz fermer
    with SessionLocal.begin() as db:
        db.get(Farmer, fid).telegram_id = 900001
        db.get(Farmer, fid).status = "green"
        db.execute(text("DELETE FROM survey_answers WHERE farmer_id = :f"), {"f": fid})  # javobi yo'q fermer
        db.execute(text("DELETE FROM subsidy_applications WHERE farmer_id = :f"), {"f": fid})
        db.execute(text("DELETE FROM reports WHERE farmer_id = :f"), {"f": fid})
    fh = farmer_headers(fid)

    before = {"d": client.get("/api/district/summary", headers=qib).json()["open_alerts"],
              "r": snapshot(client, "/api/gov/alerts", tosh)["open"], "p": snapshot(client, "/api/gov/alerts", rep)["open"],
              "diag": snapshot(client, "/api/gov/diagnoses", rep)["total"]}
    r = client.post(f"/api/farmers/{fid}/diagnoses", headers=fh, files={"image": ("leaf.jpeg", IMAGE.read_bytes(), "image/jpeg")})
    assert r.status_code == 201, r.text
    assert r.json()["alert"] is not None  # 3-chi fitoftoroz: ogohlantirish
    after_d = client.get("/api/district/summary", headers=qib).json()
    after_r, after_p = snapshot(client, "/api/gov/alerts", tosh), snapshot(client, "/api/gov/alerts", rep)
    assert after_d["open_alerts"] == before["d"] + 1
    assert after_r["open"] == before["r"] + 1 and after_p["open"] == before["p"] + 1
    assert any(a["district"] == "Qibray tumani" and a["disease"] == "fitoftoroz" and a["farmers_count"] == 3 for a in after_p["items"])
    assert snapshot(client, "/api/gov/diagnoses", rep)["total"] == before["diag"] + 1
    assert next(d for d in snapshot(client, "/api/gov/diagnoses", tosh)["diseases"] if d["disease"] == "fitoftoroz")["farmers"] >= 3

    # So'rovnoma
    s_before = [client.get("/api/gov/survey", headers=h).json()["answered"] for h in (tosh, rep)]
    d_before = client.get("/api/district/survey", headers=qib).json()["answered"]
    assert client.post(f"/api/farmers/{fid}/survey", headers=fh, json={"crop": "pomidor", "area_ha": 2}).status_code == 200
    assert client.get("/api/district/survey", headers=qib).json()["answered"] == d_before + 1
    assert [client.get("/api/gov/survey", headers=h).json()["answered"] for h in (tosh, rep)] == [n + 1 for n in s_before]

    # Subsidiya arizasi
    sub_before = [client.get("/api/gov/subsidies", headers=h).json()["total"] for h in (tosh, rep)]
    dsub = len(client.get("/api/district/subsidies", headers=qib).json())
    program = client.get(f"/api/farmers/{fid}/subsidies", headers=fh).json()["programs"][0]["id"]
    assert client.post(f"/api/farmers/{fid}/subsidies", headers=fh, json={"program_id": program, "area_ha": 1.5}).status_code == 200
    assert len(client.get("/api/district/subsidies", headers=qib).json()) == dsub + 1
    assert [client.get("/api/gov/subsidies", headers=h).json()["total"] for h in (tosh, rep)] == [n + 1 for n in sub_before]

    # Hisobot: qoralama -> yuborish -> tuman tasdiqlaydi -> viloyat/respublika CSV da
    rep_before = [client.get("/api/gov/reports", headers=h).json()["status"] for h in (tosh, rep)]
    draft = client.post(f"/api/farmers/{fid}/reports/draft", headers=fh, json={}).json()
    assert client.post(f"/api/reports/{draft['id']}/submit", headers=fh).status_code == 200
    now = [client.get("/api/gov/reports", headers=h).json()["status"] for h in (tosh, rep)]
    assert [n["submitted"] for n in now] == [b["submitted"] + 1 for b in rep_before]
    assert client.post(f"/api/district/reports/{draft['id']}/review", headers=qib, json={"action": "approve"}).status_code == 200
    now2 = [client.get("/api/gov/reports", headers=h).json()["status"] for h in (tosh, rep)]
    assert [n["approved"] for n in now2] == [b["approved"] + 1 for b in rep_before]
    csv = client.get(f"/api/gov/reports/export?district_id={q}", headers=tosh)
    assert csv.status_code == 200 and "Qibray" in csv.text


# ---------- c) Yuqoridan pastga ----------

def test_top_down(client):
    rep, tosh, qib, zang = (staff(client, e) for e in ("republic@agro.demo", "toshkent.viloyat@agro.demo", "qibray@agro.demo", "zangiota@agro.demo"))
    tid, q = region_id("Toshkent viloyati"), qibray_id()
    fid = sql("SELECT id FROM farmers WHERE telegram_id = 900001")
    fh = farmer_headers(fid)
    bell0 = client.get("/api/directives/unread-count", headers=tosh).json()["new"]

    # Respublika buyruq yuboradi (ilova fayl bilan)
    r = client.post("/api/directives", headers=rep, data={"kind": "order", "priority": "urgent", "title": "Sinov buyrug'i: sug'orish",
                    "body": "Tekshiring", "due_date": "2099-01-01", "targets": json.dumps([tid])},
                    files={"file": ("reja.txt", b"reja", "text/plain")})
    assert r.status_code == 200, r.text
    did = r.json()["id"]
    inbox = client.get("/api/directives/inbox", headers=tosh).json()
    row = next(x for x in inbox if x["directive"]["id"] == did)
    assert row["status"] == "new" and client.get("/api/directives/unread-count", headers=tosh).json()["new"] == bell0 + 1
    assert client.get(f"/api/directives/{did}/attachment", headers=tosh).text == "reja"
    assert client.get(f"/api/directives/{did}/attachment", headers=qib).status_code == 404  # hali unga yetmagan
    # Viloyat o'qiydi va tumanga uzatadi (izoh bilan); boshqa viloyat ko'ra olmaydi
    rid = row["recipient_id"]
    assert client.post(f"/api/directives/recipients/{rid}/status", headers=staff(client, "andijon.viloyat@agro.demo"), json={"status": "read"}).status_code == 404
    assert client.post(f"/api/directives/recipients/{rid}/status", headers=tosh, json={"status": "read"}).status_code == 200
    f = client.post(f"/api/directives/recipients/{rid}/forward", headers=tosh, json={"targets": [q], "comment": "Birinchi navbatda"})
    assert f.status_code == 200, f.text
    assert client.post(f"/api/directives/recipients/{rid}/forward", headers=tosh, json={"targets": [q]}).status_code == 409
    # Tuman oladi: muddat yuqoridan oshmasligi tekshiriladi
    qrow = next(x for x in client.get("/api/directives/inbox", headers=qib).json() if x["directive"]["title"].startswith("Sinov"))
    assert qrow["directive"]["comment"] == "Birinchi navbatda"
    assert client.post(f"/api/directives/recipients/{qrow['recipient_id']}/forward", headers=zang, json={"audience": {"audience": "all"}}).status_code == 404
    assert client.post(f"/api/directives/recipients/{qrow['recipient_id']}/forward", headers=qib,
                       json={"audience": {"audience": "manual", "farmer_ids": [fid]}, "due_date": "2100-01-01"}).status_code == 422
    telegram.TEST_OUTBOX.clear()
    fw = client.post(f"/api/directives/recipients/{qrow['recipient_id']}/forward", headers=qib,
                     json={"audience": {"audience": "manual", "farmer_ids": [fid]}})
    assert fw.status_code == 200 and fw.json()["delivery"]["sent"] == 1
    assert telegram.TEST_OUTBOX and telegram.TEST_OUTBOX[-1][0] == 900001 and "Sinov buyrug'i" in telegram.TEST_OUTBOX[-1][1]
    # Qibray hozir "bajarilmoqda", viloyat ham "bajarilmoqda"
    status = lambda h: next(x for x in client.get("/api/directives/inbox", headers=h).json() if x["directive"]["title"].startswith("Sinov"))["status"]
    assert status(qib) == "in_progress" and status(tosh) == "in_progress"
    # Fermer botdagi tugma bilan "bajarildi" (backend endpointi) -> zanjir bo'ylab yuqoriga
    mine = client.get(f"/api/farmers/{fid}/directives", headers=fh).json()
    frid = next(x for x in mine if x["directive"]["title"].startswith("Sinov"))["recipient_id"]
    assert client.post(f"/api/farmers/{fid}/directives/{frid}/status", headers=fh, json={"status": "done"}).status_code == 200
    assert status(qib) == "done" and status(tosh) == "done"
    out = next(x for x in client.get("/api/directives/outbox", headers=rep).json() if x["id"] == did)
    assert out["done"] == out["total"] == 1 and out["pct"] == 100
    assert out["recipients"][0]["downstream"]["farmer"] == {"total": 1, "done": 1}
    assert "full_name" not in json.dumps(out)  # respublika fermer ismini ko'rmaydi
    # Orqaga qaytarib bo'lmaydi; e'londa "bajarilmoqda" yo'q; bajarildi izohsiz bo'lmaydi
    assert client.post(f"/api/directives/recipients/{rid}/status", headers=tosh, json={"status": "read"}).status_code == 409
    # Muddati o'tgan buyruq: sanoq
    client.post("/api/directives", headers=rep, data={"kind": "order", "title": "Eski buyruq", "due_date": "2000-01-01", "targets": json.dumps([tid])})
    assert client.get("/api/directives/unread-count", headers=rep).json()["overdue"] >= 1
    old = next(x for x in client.get("/api/directives/outbox", headers=rep).json() if x["title"] == "Eski buyruq")
    assert old["overdue"] == 1
    orow = next(x for x in client.get("/api/directives/inbox", headers=tosh).json() if x["directive"]["title"] == "Eski buyruq")
    assert client.post(f"/api/directives/recipients/{orow['recipient_id']}/status", headers=tosh, json={"status": "done"}).status_code == 422
    # Viloyat respublikaga emas, faqat o'z tumanlariga yuboradi
    andijon_district = sql("SELECT id FROM districts WHERE region_id=:r LIMIT 1", r=region_id("Andijon viloyati"))
    assert client.post("/api/directives", headers=tosh, data={"kind": "announcement", "title": "Boshqa viloyat", "targets": json.dumps([andijon_district])}).status_code == 403


# ---------- d) Filtr ----------

def test_filter_single_district(client):
    rep = staff(client, "republic@agro.demo")
    q = qibray_id()
    n = sql("SELECT count(*) FROM farmers WHERE district_id=:d", d=q)
    for path in ("overview", "alerts", "diagnoses", "crops", "water", "survey", "subsidies", "reports", "farmers", "shops"):
        assert client.get(f"/api/gov/{path}", headers=rep, params={"district_id": q}).status_code == 200, path
    ov = client.get("/api/gov/overview", headers=rep, params={"region_id": region_id("Toshkent viloyati"), "district_id": q}).json()
    assert ov["kpi"]["farmers"] == n and ov["kpi"]["districts"] == 1 and [d["name"] for r in ov["regions"] for d in r["districts"]] == ["Qibray tumani"]
    assert {a["district"] for a in client.get("/api/gov/alerts", headers=rep, params={"district_id": q}).json()["items"]} <= {"Qibray tumani"}
    assert client.get("/api/gov/farmers", headers=rep, params={"district_id": q}).json()["total"]["total"] == n
    assert [d["name"] for d in client.get("/api/gov/water", headers=rep, params={"district_id": q}).json()["districts"]] == ["Qibray tumani"]
    sv = client.get("/api/gov/survey", headers=rep, params={"district_id": q}).json()
    assert sv["farmers"] == n and all(d["district"] == "Qibray tumani" for d in sv["districts"])
    sh = client.get("/api/gov/shops", headers=rep, params={"district_id": q}).json()
    assert sh["shops"] == sql("SELECT count(*) FROM shops WHERE district_id=:d", d=q)
    assert client.get("/api/gov/overview", headers=rep, params={"region_id": region_id("Andijon viloyati"), "district_id": q}).status_code == 422


# ---------- e) Huquqlar va Data Firewall ----------

def test_permissions(client):
    rep, tosh, andi = staff(client, "republic@agro.demo"), staff(client, "toshkent.viloyat@agro.demo"), staff(client, "andijon.viloyat@agro.demo")
    qib, zang = staff(client, "qibray@agro.demo"), staff(client, "zangiota@agro.demo")
    q, tid, aid = qibray_id(), region_id("Toshkent viloyati"), region_id("Andijon viloyati")
    a_district = sql("SELECT id FROM districts WHERE region_id=:r LIMIT 1", r=aid)
    # Viloyat boshqa viloyatni ko'ra olmaydi
    assert client.get("/api/gov/overview", headers=tosh, params={"region_id": aid}).status_code == 403
    assert client.get("/api/gov/overview", headers=tosh, params={"district_id": a_district}).status_code == 403
    assert client.get("/api/gov/water", headers=andi, params={"district_id": q}).status_code == 403
    assert client.get("/api/farmers", headers=tosh, params={"district_id": a_district}).status_code == 403
    assert client.get("/api/gov/scope", headers=tosh).json()["regions"] == [{"id": tid, "name": "Toshkent viloyati"}]
    # Viloyat o'z viloyatini region_id bilan ham so'ray oladi, lekin natija o'z viloyati
    assert client.get("/api/gov/overview", headers=andi).json()["kpi"]["regions"] == 1
    # Tuman boshqa tumanni ko'ra olmaydi
    qibray_farmer = sql("SELECT id FROM farmers WHERE district_id=:d LIMIT 1", d=q)
    assert client.get(f"/api/district/farmers/{qibray_farmer}", headers=zang).status_code == 404
    assert client.get("/api/farmers", headers=zang, params={"district_id": q}).status_code == 403
    assert client.get(f"/api/farmers/{qibray_farmer}", headers=zang).status_code == 404
    # Tuman va fermer yig'ma endpointlarga kira olmaydi; viloyat/respublika tuman endpointlariga kira olmaydi
    for path in ("overview", "alerts", "diagnoses", "crops", "farmers", "subsidies", "reports", "shops", "survey", "water", "scope"):
        assert client.get(f"/api/gov/{path}", headers=qib).status_code == 403, path
        assert client.get(f"/api/gov/{path}").status_code == 401, path
        assert client.get(f"/api/gov/{path}", headers=farmer_headers(qibray_farmer)).status_code == 403, path
    for h in (rep, tosh):
        assert client.get("/api/district/summary", headers=h).status_code == 403
        assert client.get("/api/district/farmers", headers=h).status_code == 403
    # Moliya va xodimlar hech bir davlat endpointida yo'q (kalit nomlari bo'yicha) va fermer ismlari yo'q
    fin = sql("SELECT id FROM farmers LIMIT 1")
    assert client.get(f"/api/farmers/{fin}/finance", headers=rep).status_code in (403, 404)
    assert client.get(f"/api/farmers/{fin}/workers", headers=tosh).status_code in (403, 404)
    for role, h in (("republic", rep), ("region", tosh)):
        for path in ("scope", "overview", "alerts", "diagnoses", "crops", "water", "survey", "subsidies", "reports", "farmers", "shops"):
            body = client.get(f"/api/gov/{path}", headers=h).json()
            bad = FORBIDDEN & set(keys(body))
            assert not bad, f"{role}/{path}: {bad}"
            assert "full_name" not in set(keys(body)), f"{role}/{path}: fermer ismi"
        for path in ("inbox", "outbox", "options", "unread-count"):
            assert not FORBIDDEN & set(keys(client.get(f"/api/directives/{path}", headers=h).json()))
