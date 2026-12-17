"""Suv moduli sinovlari: Kc, samarali yog'in, balans, indeks holati, qayta taqsimlash, sug'orish jadvali.
Ishga tushirish: cd backend && venv/bin/python -m pytest tests -q"""
import pytest

from app.services import irrigation, water
from app.water_data import BASINS, DISTRICT_CANAL, KC


def test_kc_by_stage():
    ini, mid, end = KC["pomidor"]
    assert water.kc_for("pomidor", "ekishga tayyorgarlik") == ini
    assert water.kc_for("pomidor", "gullash") == mid
    assert water.kc_for("pomidor", "hosil pishishi") == end
    assert water.kc_for("pomidor", "o'sish") == pytest.approx((ini + mid) / 2, abs=0.001)
    assert water.kc_for("pomidor", None) == mid  # noma'lum bosqich -> Kc_mid
    assert water.kc_for("noma'lum ekin", "gullash") == 1.0


def test_all_required_crops_have_kc():
    for crop in ("paxta", "bug'doy", "piyoz", "sabzi", "kartoshka", "pomidor", "olma", "bodring"):
        assert crop in KC


def test_status_thresholds():
    assert water.status_of(0.59) == "red"
    assert water.status_of(0.6) == "yellow"
    assert water.status_of(0.9) == "yellow"
    assert water.status_of(0.91) == "green"
    assert water.status_of(None) == "none"


def test_effective_rain():
    assert water.effective_rain_mm(0) == 0
    assert 0 < water.effective_rain_mm(10) < 10  # bir qismi oqib ketadi
    assert water.effective_rain_mm(100) == pytest.approx(125 / 3 + 10)


def test_soil_reserve_capped_and_floored():
    assert water.soil_reserve_mm(0.10, 0.10) == 0  # so'lish nuqtasidan past
    full = (water.THETA_FC - water.THETA_WP) * 280
    assert water.soil_reserve_mm(0.9, 0.9) == pytest.approx(full)  # sig'imdan ortig'i hisobga olinmaydi


def test_balance_formula_by_hand():
    """1 ga pomidor (gullash, Kc=1.15), 7 kun ET0=5 mm, yog'in yo'q, tuproq quruq (zaxira 0)."""
    b = water.balance([5.0] * 7, [0] * 7, {"m0_7": 0.1, "m7_28": 0.1}, [("pomidor", "gullash", 1.0)])
    etc = 35 * 1.15  # mm
    assert b["crops"][0]["etc_mm"] == pytest.approx(etc, abs=0.1)
    assert b["demand_m3"] == round(etc * 10)  # 1 ga × mm × 10
    assert b["available_m3"] == 0
    assert b["index"] == 0 and b["status"] == "red"
    assert b["deficit_m3"] == b["demand_m3"]


def test_index_is_available_over_demand():
    b = water.balance([5.0] * 7, [0] * 7, {"m0_7": 0.30, "m7_28": 0.30}, [("pomidor", "gullash", 1.0)])
    assert b["index"] == pytest.approx(b["available_m3"] / b["demand_m3"], abs=0.01)
    assert b["soil_mm"] == pytest.approx(50.4)


def test_district_demand_is_sum_of_crops():
    fields = [("paxta", "gullash", 10.0), ("piyoz", "o'sish", 4.0)]
    b = water.balance([4.0] * 7, [0] * 7, {}, fields)
    assert b["demand_m3"] == sum(c["demand_m3"] for c in b["crops"])
    assert b["area_ha"] == 14.0


def test_no_fields_means_no_index():
    b = water.balance([4.0] * 7, [0] * 7, {"m0_7": 0.3, "m7_28": 0.3}, [])
    assert b["index"] is None and b["status"] == "none"


def _row(i, name, canal, status, deficit=0, surplus=0):
    return {"id": i, "name": name, "canal_system": canal,
            "balance": {"index_canal": 1.0, "status_canal": status, "deficit_canal_m3": deficit, "surplus_canal_m3": surplus,
                        "canal_m3": 10**9}}


def test_recommend_only_green_to_red_in_same_canal():
    rows = [_row(1, "A", "K1", "green", surplus=50_000), _row(2, "B", "K1", "red", deficit=20_000),
            _row(3, "C", "K2", "green", surplus=90_000), _row(4, "D", "K2", "yellow")]
    recs = water.recommend(rows)
    assert len(recs) == 1
    assert (recs[0]["from_id"], recs[0]["to_id"]) == (1, 2)
    assert recs[0]["volume_m3"] == 20_000
    assert recs[0]["volume_m3_day"] == round(20_000 / 7, -1)


def test_natural_mode_has_no_recommendations():
    rows = [_row(1, "A", "K1", "green", surplus=50_000), _row(2, "B", "K1", "red", deficit=20_000)]
    assert water.recommend(rows, "natural") == []


def test_donor_gives_only_canal_water():
    """Yashil tuman ortig'i katta bo'lsa ham, faqat o'z kanal suvidan ortig'ini beradi (yog'in/tuproqni emas)."""
    rows = [_row(1, "A", "K1", "green", surplus=80_000), _row(2, "B", "K1", "red", deficit=60_000)]
    rows[0]["balance"]["canal_m3"] = 10_000
    assert water.recommend(rows)[0]["volume_m3"] == 10_000


def test_canal_index_formula():
    """Indeks = (samarali yog'in + tuproq zaxirasi + kanal limiti × 7 kun) / ehtiyoj."""
    b = water.balance([5.0] * 7, [0] * 7, {"m0_7": 0.1, "m7_28": 0.1}, [("pomidor", "gullash", 1.0)], None, 20)
    assert b["canal_m3"] == 140 and b["available_canal_m3"] == 140
    assert b["index_canal"] == pytest.approx(140 / b["demand_m3"], abs=0.01)
    assert b["index"] == 0 and b["status"] == "red"  # tabiiy indeks kanalsiz


def test_recommend_never_crosses_canal_or_basin():
    """Qizil tuman boshqa kanal (demak, boshqa havza) dagi yashil tumandan hech qachon olmaydi."""
    rows = [_row(1, "A", "K1", "green", surplus=99_999), _row(2, "B", "K2", "red", deficit=50_000)]
    assert water.recommend(rows) == []


def test_recommend_respects_donor_surplus_and_min_volume():
    rows = [_row(1, "A", "K1", "green", surplus=30_000), _row(2, "B", "K1", "red", deficit=20_000),
            _row(3, "C", "K1", "red", deficit=20_000), _row(4, "D", "K1", "green", surplus=500)]
    recs = water.recommend(rows)
    assert sum(r["volume_m3"] for r in recs if r["from_id"] == 1) <= 30_000
    assert all(r["from_id"] != 4 for r in recs)  # 1000 m³ dan kam hajm tavsiya qilinmaydi


def test_every_canal_belongs_to_one_basin():
    seen = {}
    for basin, canals in BASINS.items():
        for canal in canals:
            assert canal.endswith("(demo)")
            assert seen.setdefault(canal, basin) == basin
    assert {b for b, _ in DISTRICT_CANAL.values()} == {"Sirdaryo", "Amudaryo", "Zarafshon", "Chirchiq-Ohangaron"}


def _days(rain=None, n=7):
    rain = rain or [0] * n
    return [{"date": f"2026-07-{i + 1:02d}", "et0": 6.0, "rain": rain[i], "t_min": 22, "t_max": 38} for i in range(n)]


def test_irrigation_skips_on_rain_and_irrigates_when_dry():
    dry = irrigation.field_schedule(_days(), {"m0_7": 0.13, "m7_28": 0.13}, "pomidor", "gullash", 2.0)
    assert dry[0]["irrigate"] and dry[0]["reason"] == "heat" and dry[0]["m3"] > 0
    rainy = irrigation.field_schedule(_days([0, 12, 0, 0, 0, 0, 0]), {"m0_7": 0.13, "m7_28": 0.13}, "pomidor", "gullash", 2.0)
    assert not rainy[1]["irrigate"] and rainy[1]["reason"] == "rain"


def test_irrigation_wet_soil_means_no_water():
    days = irrigation.field_schedule(_days(), {"m0_7": 0.35, "m7_28": 0.35}, "bug'doy", "hosil pishishi", 1.0)
    assert not days[0]["irrigate"] and days[0]["reason"] == "soil_ok"


def test_saved_water_never_negative():
    assert irrigation.saved_for_day({"baseline_m3": 10, "m3": 25})[2] == 0
    assert irrigation.saved_for_day({"baseline_m3": 40, "m3": 10})[2] == 30


def test_july_period_uses_july_stage_kc():
    """Tarixiy rejimda Kc fermer kiritgan bosqichdan emas, iyuldagi bosqichdan olinadi (bug'doy iyulda pishish: Kc_end)."""
    days = [{"date": f"2026-07-{d}", "et0": 7.0, "rain": 0, "t_min": 22, "t_max": 38} for d in range(15, 22)]
    climate = {"days": days, "today": "2026-07-15", "soil": {"m0_7": 0.12, "m7_28": 0.12}}
    fields = [("bug'doy", "ekishga tayyorgarlik", 1.0), ("paxta", "ekishga tayyorgarlik", 1.0)]
    live = water.district_water(climate, fields, water.LIVE)
    july = water.district_water(climate, fields, water.JULY)
    kc = {c["crop"]: c["kc"] for c in july["crops"]}
    assert kc == {"bug'doy": KC["bug'doy"][2], "paxta": KC["paxta"][1]}
    assert {c["crop"]: c["kc"] for c in live["crops"]}["paxta"] == KC["paxta"][0]
    assert july["demand_m3"] > live["demand_m3"]
