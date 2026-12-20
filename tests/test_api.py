"""Automatische Tests für die RegioStrom FastAPI-Endpunkte (Stufe M3 & M4)."""

from pathlib import Path

import duckdb
from fastapi.testclient import TestClient

from backend.app import create_app


def _create_mini_data(data_dir: Path) -> None:
    con = duckdb.connect()
    con.execute(
        f"""
        COPY (
            SELECT '26345' AS plz, 'solar' AS energy_type, 'in_betrieb' AS status, 100.0 AS capacity_kw, 0.0 AS storage_kwh, 10::BIGINT AS unit_count
            UNION ALL
            SELECT '26345', 'speicher', 'in_betrieb', 20.0, 50.0, 5::BIGINT
            UNION ALL
            SELECT '26345', 'wind', 'in_planung', 3000.0, 0.0, 1::BIGINT
        ) TO '{(data_dir / "plz_summary.parquet").as_posix()}' (FORMAT PARQUET)
        """
    )
    con.execute(
        f"""
        COPY (
            SELECT '26345' AS plz, '2010-05' AS month, 'solar' AS energy_type, 40.0 AS delta_kw, 0.0 AS delta_kwh, 4::BIGINT AS delta_count
            UNION ALL
            SELECT '26345', '2026-10', 'solar', 60.0, 0.0, 6::BIGINT
        ) TO '{(data_dir / "plz_timeseries.parquet").as_posix()}' (FORMAT PARQUET)
        """
    )
    con.execute(
        f"""
        COPY (
            SELECT '26345' AS plz, 'Bockhorn' AS name, 1000::BIGINT AS population, 10.0 AS area_km2, 53.39 AS center_lat, 8.01 AS center_lon
        ) TO '{(data_dir / "plz_meta.parquet").as_posix()}' (FORMAT PARQUET)
        """
    )
    con.close()


def test_api_endpoints(tmp_path: Path) -> None:
    _create_mini_data(tmp_path)
    client = TestClient(create_app(data_dir=tmp_path))

    # 1. Meta
    r_meta = client.get("/api/meta")
    assert r_meta.status_code == 200
    assert r_meta.json()["data_trust"] == "registerdaten"

    # 2. Suche
    r_search = client.get("/api/search?q=Bock")
    assert r_search.status_code == 200
    assert r_search.json()[0]["plz"] == "26345"

    # 3. PLZ Detail & Fingerabdruck
    r_detail = client.get("/api/plz/26345")
    assert r_detail.status_code == 200
    data = r_detail.json()
    assert data["name"] == "Bockhorn"
    assert data["in_betrieb"]["speicher"]["storage_kwh"] == 50.0
    assert data["in_planung"]["wind"]["capacity_kw"] == 3000.0
    assert data["fingerprint"]["kw_per_capita"] == 0.1

    # 4. Karten-Übersicht
    r_map = client.get("/api/map/summary")
    assert r_map.status_code == 200
    assert r_map.json()["26345"]["solar_kw"] == 100.0

    # 5. Zeitraffer (M4)
    r_tl_2015 = client.get("/api/map/timelapse?year=2015")
    assert r_tl_2015.status_code == 200
    assert r_tl_2015.json()["plz"]["26345"]["solar_kw"] == 40.0

    r_tl_2026 = client.get("/api/map/timelapse?year=2026")
    assert r_tl_2026.status_code == 200
    assert r_tl_2026.json()["plz"]["26345"]["solar_kw"] == 100.0

    # 6. Ranglisten (M4)
    r_rank = client.get("/api/rankings?metric=ee_per_capita&limit=10")
    assert r_rank.status_code == 200
    items = r_rank.json()["items"]
    assert len(items) == 1
    assert items[0]["plz"] == "26345"
    assert items[0]["value"] == 0.1