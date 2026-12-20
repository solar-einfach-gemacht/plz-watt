"""
RegioStrom – Backend API (Stufe M6 / v0.1.0)
Schlankes FastAPI-Backend auf Basis von DuckDB + Parquet/GeoJSON (100 % offline-fähig).
Trennt strikt zwischen:
- registerdaten (MaStR-Bestand, Zeitraffer, Ranglisten)
- modelliert (transparente Jahres-Erzeugungs- und Verbrauchsschätzung)
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data" / "processed"
FRONTEND_DIR = BASE_DIR / "frontend"

# Transparente Modellannahmen für die Jahresbilanz (Stufe M5, data_trust="modelliert")
FULL_LOAD_HOURS = {
    "solar": 950,       # kWh pro kWp und Jahr (DE-Mittelwert)
    "balkon_pv": 850,   # etwas geringer wegen nicht-optimaler Ausrichtung
    "wind": 2200,       # Onshore-DE-Mittelwert
    "biomasse": 5500,   # Grundlastfähige Biogasanlagen
    "wasser": 4000,     # Laufwasserkraft
}
HOUSEHOLD_DEMAND_KWH_PER_CAPITA = 1600.0   # ca. 1,6 MWh/Einw./Jahr (reiner Haushaltsstrom)
HOUSEHOLD_AVG_KWH_PER_YEAR = 3200.0        # ca. 3.200 kWh/Jahr für einen 2-Personen-Haushalt
HOUSEHOLD_AVG_KWH_PER_DAY = HOUSEHOLD_AVG_KWH_PER_YEAR / 365.0


def create_app(data_dir: Path = DEFAULT_DATA_DIR) -> FastAPI:
    app = FastAPI(
        title="RegioStrom API",
        version="0.1.0",
        description="Offenes regionales Energie-Dashboard auf Basis von MaStR & Zensus 2022.",
    )

    # Lokale Frontend-Bibliotheken (z. B. Leaflet) offline ausliefern
    vendor_dir = FRONTEND_DIR / "vendor"
    if vendor_dir.exists():
        app.mount("/vendor", StaticFiles(directory=vendor_dir), name="vendor")

    summary_file = data_dir / "plz_summary.parquet"
    timeseries_file = data_dir / "plz_timeseries.parquet"
    meta_file = data_dir / "plz_meta.parquet"
    boundaries_file = data_dir / "plz_boundaries.geojson"

    # Kleiner RAM-Cache für blitzschnelles Ziehen am Zeitraffer-Regler
    timelapse_cache: dict[int, dict[str, dict[str, float]]] = {}

    def _query(sql: str, params: list[Any] | None = None) -> list[tuple]:
        con = duckdb.connect(database=":memory:")
        try:
            return con.execute(sql, params or []).fetchall()
        finally:
            con.close()

    def _get_de_benchmarks() -> dict[str, float]:
        """Berechnet Deutschland-Durchschnittswerte (in_betrieb) für den Fingerabdruck-Vergleich."""
        if not summary_file.exists() or not meta_file.exists():
            return {"kw_per_capita": 0.0, "kw_per_km2": 0.0, "solar_kw_per_capita": 0.0, "wind_kw_per_capita": 0.0}

        pop_area = _query(
            f"SELECT SUM(population), SUM(area_km2) FROM '{meta_file.as_posix()}'"
        )[0]
        total_pop = float(pop_area[0] or 1)
        total_area = float(pop_area[1] or 1)

        rows = _query(
            f"""
            SELECT energy_type, SUM(capacity_kw)
            FROM '{summary_file.as_posix()}'
            WHERE status = 'in_betrieb'
            GROUP BY energy_type
            """
        )
        by_type = {r[0]: float(r[1] or 0.0) for r in rows}
        ee_kw = (
            by_type.get("solar", 0.0)
            + by_type.get("balkon_pv", 0.0)
            + by_type.get("wind", 0.0)
            + by_type.get("biomasse", 0.0)
            + by_type.get("wasser", 0.0)
        )
        solar_kw = by_type.get("solar", 0.0) + by_type.get("balkon_pv", 0.0)
        wind_kw = by_type.get("wind", 0.0)

        return {
            "kw_per_capita": round(ee_kw / total_pop, 3),
            "kw_per_km2": round(ee_kw / total_area, 2),
            "solar_kw_per_capita": round(solar_kw / total_pop, 3),
            "wind_kw_per_capita": round(wind_kw / total_pop, 3),
        }

    @app.get("/")
    def serve_frontend() -> FileResponse:
        index_path = FRONTEND_DIR / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Frontend noch nicht angelegt (frontend/index.html).")
        return FileResponse(index_path)

    @app.get("/help")
    def serve_help() -> FileResponse:
        help_path = FRONTEND_DIR / "help.html"
        if not help_path.exists():
            raise HTTPException(status_code=404, detail="Hilfe-Seite nicht gefunden (frontend/help.html).")
        return FileResponse(help_path)

    @app.get("/api/meta")
    def get_meta() -> dict[str, Any]:
        updated = None
        if summary_file.exists():
            updated = datetime.fromtimestamp(summary_file.stat().st_mtime).strftime("%Y-%m-%d")

        current_year = datetime.now().year
        current_month = datetime.now().strftime("%Y-%m")
        max_year = current_year
        if timeseries_file.exists():
            row = _query(
                f"SELECT MAX(month) FROM '{timeseries_file.as_posix()}' WHERE month <= ?",
                [current_month],
            )[0]
            if row and row[0] and len(row[0]) >= 4:
                max_year = min(current_year, int(row[0][:4]))

        return {
            "project": "RegioStrom",
            "version": "0.1.0",
            "data_trust": "registerdaten",
            "data_updated": updated,
            "timelapse_min_year": 2000,
            "timelapse_max_year": max_year,
            "sources": [
                {"name": "Marktstammdatenregister (MaStR)", "license": "dl-de/by-2-0"},
                {"name": "Destatis Zensus 2022 (100m-Gitter)", "license": "dl-de/by-2-0"},
                {"name": "OpenStreetMap PLZ-Polygone", "license": "ODbL"},
            ],
            "benchmarks_de": _get_de_benchmarks(),
        }

    @app.get("/api/search")
    def search_plz(q: str = Query(..., min_length=1, max_length=50)) -> list[dict[str, Any]]:
        if not meta_file.exists():
            return []
        term = q.strip()
        rows = _query(
            f"""
            SELECT plz, name, population
            FROM '{meta_file.as_posix()}'
            WHERE plz LIKE ? OR LOWER(name) LIKE LOWER(?)
            ORDER BY
                CASE WHEN plz = ? THEN 0 WHEN plz LIKE ? THEN 1 ELSE 2 END,
                population DESC
            LIMIT 12
            """,
            [f"{term}%", f"%{term}%", term, f"{term}%"],
        )
        return [{"plz": r[0], "name": r[1], "population": int(r[2])} for r in rows]

    @app.get("/api/plz/{plz}")
    def get_plz_detail(plz: str) -> dict[str, Any]:
        plz = plz.strip()
        if not summary_file.exists():
            raise HTTPException(status_code=503, detail="MaStR-Daten nicht gefunden.")

        meta_rows = (
            _query(
                f"SELECT plz, name, population, area_km2, center_lat, center_lon "
                f"FROM '{meta_file.as_posix()}' WHERE plz = ?",
                [plz],
            )
            if meta_file.exists()
            else []
        )

        unit_rows = _query(
            f"""
            SELECT energy_type, status, capacity_kw, storage_kwh, unit_count
            FROM '{summary_file.as_posix()}'
            WHERE plz = ?
            """,
            [plz],
        )

        if not meta_rows and not unit_rows:
            raise HTTPException(status_code=404, detail=f"PLZ {plz} nicht gefunden.")

        if meta_rows:
            _, name, population, area_km2, center_lat, center_lon = meta_rows[0]
        else:
            name, population, area_km2, center_lat, center_lon = "Sonder-PLZ (ohne Fläche)", 0, 0.0, None, None

        in_betrieb: dict[str, dict[str, Any]] = {}
        in_planung: dict[str, dict[str, Any]] = {}

        for etype, status, cap_kw, stor_kwh, cnt in unit_rows:
            entry = {
                "capacity_kw": round(float(cap_kw), 2),
                "storage_kwh": round(float(stor_kwh), 2),
                "unit_count": int(cnt),
            }
            if status == "in_betrieb":
                in_betrieb[etype] = entry
            elif status == "in_planung":
                in_planung[etype] = entry

        ee_types = ("solar", "balkon_pv", "wind", "biomasse", "wasser")
        total_ee_kw = sum(in_betrieb.get(t, {}).get("capacity_kw", 0.0) for t in ee_types)
        total_solar_kw = (
            in_betrieb.get("solar", {}).get("capacity_kw", 0.0)
            + in_betrieb.get("balkon_pv", {}).get("capacity_kw", 0.0)
        )
        total_wind_kw = in_betrieb.get("wind", {}).get("capacity_kw", 0.0)

        recent_12m: dict[str, dict[str, Any]] = {}
        if timeseries_file.exists():
            current_month = datetime.now().strftime("%Y-%m")
            max_month_row = _query(
                f"SELECT MAX(month) FROM '{timeseries_file.as_posix()}' WHERE month <= ?",
                [current_month],
            )[0]
            max_month = max_month_row[0]
            if max_month and len(max_month) == 7:
                year, month = int(max_month[:4]), int(max_month[5:7])
                cutoff = f"{year - 1:04d}-{month:02d}"
                ts_rows = _query(
                    f"""
                    SELECT energy_type, ROUND(SUM(delta_kw), 2), ROUND(SUM(delta_kwh), 2), SUM(delta_count)
                    FROM '{timeseries_file.as_posix()}'
                    WHERE plz = ? AND month > ? AND month <= ?
                    GROUP BY energy_type
                    """,
                    [plz, cutoff, max_month],
                )
                for etype, d_kw, d_kwh, d_cnt in ts_rows:
                    recent_12m[etype] = {
                        "delta_kw": float(d_kw or 0.0),
                        "delta_kwh": float(d_kwh or 0.0),
                        "delta_count": int(d_cnt or 0),
                    }

        benchmarks = _get_de_benchmarks()
        pop = int(population or 0)
        area = float(area_km2 or 0.0)

        return {
            "plz": plz,
            "name": name,
            "data_trust": "registerdaten",
            "meta": {
                "population": pop,
                "area_km2": round(area, 2),
                "center_lat": center_lat,
                "center_lon": center_lon,
            },
            "in_betrieb": in_betrieb,
            "in_planung": in_planung,
            "recent_12m": recent_12m,
            "fingerprint": {
                "total_ee_kw": round(total_ee_kw, 2),
                "kw_per_capita": round(total_ee_kw / pop, 3) if pop > 0 else None,
                "kw_per_km2": round(total_ee_kw / area, 2) if area > 0 else None,
                "solar_kw_per_capita": round(total_solar_kw / pop, 3) if pop > 0 else None,
                "wind_kw_per_capita": round(total_wind_kw / pop, 3) if pop > 0 else None,
                "benchmarks_de": benchmarks,
            },
        }

    @app.get("/api/plz/{plz}/model")
    def get_plz_model(plz: str) -> dict[str, Any]:
        """Transparente Jahres-Energiebilanz & Haushalts-Vergleiche (data_trust='modelliert')."""
        plz = plz.strip()
        if not summary_file.exists():
            raise HTTPException(status_code=503, detail="MaStR-Daten nicht gefunden.")

        meta_rows = (
            _query(f"SELECT population FROM '{meta_file.as_posix()}' WHERE plz = ?", [plz])
            if meta_file.exists()
            else []
        )
        pop = int(meta_rows[0][0]) if meta_rows else 0

        unit_rows = _query(
            f"""
            SELECT energy_type, capacity_kw, storage_kwh
            FROM '{summary_file.as_posix()}'
            WHERE plz = ? AND status = 'in_betrieb'
            """,
            [plz],
        )
        if not meta_rows and not unit_rows:
            raise HTTPException(status_code=404, detail=f"PLZ {plz} nicht gefunden.")

        cap_by_type = {r[0]: float(r[1] or 0.0) for r in unit_rows}
        storage_kwh = sum(float(r[2] or 0.0) for r in unit_rows if r[0] == "speicher")

        gen_mwh: dict[str, float] = {}
        for etype, flh in FULL_LOAD_HOURS.items():
            gen_mwh[etype] = round((cap_by_type.get(etype, 0.0) * flh) / 1000.0, 1)

        solar_total_mwh = round(gen_mwh["solar"] + gen_mwh["balkon_pv"], 1)
        total_gen_mwh = round(sum(gen_mwh.values()), 1)

        demand_households_mwh = round((pop * HOUSEHOLD_DEMAND_KWH_PER_CAPITA) / 1000.0, 1)
        coverage_pct = (
            round((total_gen_mwh / demand_households_mwh) * 100.0, 1)
            if demand_households_mwh > 0
            else None
        )

        hh_solar = int(round((solar_total_mwh * 1000.0) / HOUSEHOLD_AVG_KWH_PER_YEAR))
        hh_wind = int(round((gen_mwh["wind"] * 1000.0) / HOUSEHOLD_AVG_KWH_PER_YEAR))
        hh_total = int(round((total_gen_mwh * 1000.0) / HOUSEHOLD_AVG_KWH_PER_YEAR))
        hh_storage_1day = int(round(storage_kwh / HOUSEHOLD_AVG_KWH_PER_DAY))

        return {
            "plz": plz,
            "data_trust": "modelliert",
            "estimated_generation_mwh": {
                "solar_total": solar_total_mwh,
                "wind": gen_mwh["wind"],
                "biomasse": gen_mwh["biomasse"],
                "wasser": gen_mwh["wasser"],
                "total": total_gen_mwh,
            },
            "estimated_demand_mwh": {
                "households_only": demand_households_mwh,
            },
            "annual_coverage_households_pct": coverage_pct,
            "household_equivalents": {
                "solar_households": hh_solar,
                "wind_households": hh_wind,
                "total_households": hh_total,
                "storage_households_24h": hh_storage_1day,
            },
            "assumptions": {
                "full_load_hours": FULL_LOAD_HOURS,
                "household_kwh_per_capita": HOUSEHOLD_DEMAND_KWH_PER_CAPITA,
                "reference_household_kwh_per_year": HOUSEHOLD_AVG_KWH_PER_YEAR,
            },
            "disclaimer": (
                "Modellschätzung auf Basis bundesweiter Volllaststunden und reiner Privathaushalte "
                "(ohne Gewerbe/Industrie). Eine rechnerische Jahresdeckung von 100 % bedeutet keine "
                "stündliche Versorgungssicherheit."
            ),
        }

    @app.get("/api/plz/{plz}/timeline")
    def get_plz_timeline(plz: str) -> dict[str, Any]:
        if not timeseries_file.exists():
            raise HTTPException(status_code=503, detail="Zeitreihendaten nicht gefunden.")
        rows = _query(
            f"""
            SELECT month, energy_type, delta_kw, delta_kwh, delta_count
            FROM '{timeseries_file.as_posix()}'
            WHERE plz = ?
            ORDER BY month, energy_type
            """,
            [plz.strip()],
        )
        return {
            "plz": plz.strip(),
            "data_trust": "registerdaten",
            "events": [
                {
                    "month": r[0],
                    "energy_type": r[1],
                    "delta_kw": float(r[2]),
                    "delta_kwh": float(r[3]),
                    "delta_count": int(r[4]),
                }
                for r in rows
            ],
        }

    @app.get("/api/map/summary")
    def get_map_summary() -> dict[str, dict[str, float]]:
        """Kompakte Kennzahlen pro PLZ für die schnelle Färbung der Deutschlandkarte."""
        if not summary_file.exists() or not meta_file.exists():
            return {}
        rows = _query(
            f"""
            WITH agg AS (
                SELECT
                    plz,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv') THEN capacity_kw ELSE 0 END) AS solar_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='wind' THEN capacity_kw ELSE 0 END) AS wind_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='speicher' THEN storage_kwh ELSE 0 END) AS storage_kwh,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN capacity_kw ELSE 0 END) AS ee_kw,
                    SUM(CASE WHEN status='in_planung' THEN capacity_kw ELSE 0 END) AS planned_kw
                FROM '{summary_file.as_posix()}'
                GROUP BY plz
            )
            SELECT
                m.plz,
                ROUND(COALESCE(a.ee_kw, 0), 1) AS ee_kw,
                ROUND(COALESCE(a.solar_kw, 0), 1) AS solar_kw,
                ROUND(COALESCE(a.wind_kw, 0), 1) AS wind_kw,
                ROUND(COALESCE(a.storage_kwh, 0), 1) AS storage_kwh,
                ROUND(COALESCE(a.planned_kw, 0), 1) AS planned_kw,
                CASE WHEN m.population > 0 THEN ROUND(COALESCE(a.ee_kw, 0) / m.population, 3) ELSE 0 END AS ee_per_capita
            FROM '{meta_file.as_posix()}' m
            LEFT JOIN agg a ON m.plz = a.plz
            """
        )
        return {
            r[0]: {
                "ee_kw": float(r[1]),
                "solar_kw": float(r[2]),
                "wind_kw": float(r[3]),
                "storage_kwh": float(r[4]),
                "planned_kw": float(r[5]),
                "ee_per_capita": float(r[6]),
            }
            for r in rows
        }

    @app.get("/api/map/timelapse")
    def get_map_timelapse(year: int = Query(..., ge=2000, le=2030)) -> dict[str, Any]:
        """Liefert den kumulierten Ausbaustand pro PLZ bis Ende des gewählten Jahres (YYYY-12)."""
        if not timeseries_file.exists() or not meta_file.exists():
            return {"year": year, "data_trust": "registerdaten", "plz": {}}

        if year not in timelapse_cache:
            cutoff = f"{year:04d}-12"
            rows = _query(
                f"""
                WITH agg AS (
                    SELECT
                        plz,
                        GREATEST(0, SUM(CASE WHEN energy_type IN ('solar','balkon_pv') THEN delta_kw ELSE 0 END)) AS solar_kw,
                        GREATEST(0, SUM(CASE WHEN energy_type='wind' THEN delta_kw ELSE 0 END)) AS wind_kw,
                        GREATEST(0, SUM(CASE WHEN energy_type='speicher' THEN delta_kwh ELSE 0 END)) AS storage_kwh,
                        GREATEST(0, SUM(CASE WHEN energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN delta_kw ELSE 0 END)) AS ee_kw
                    FROM '{timeseries_file.as_posix()}'
                    WHERE month <= ?
                    GROUP BY plz
                )
                SELECT
                    m.plz,
                    ROUND(COALESCE(a.ee_kw, 0), 1) AS ee_kw,
                    ROUND(COALESCE(a.solar_kw, 0), 1) AS solar_kw,
                    ROUND(COALESCE(a.wind_kw, 0), 1) AS wind_kw,
                    ROUND(COALESCE(a.storage_kwh, 0), 1) AS storage_kwh,
                    CASE WHEN m.population > 0 THEN ROUND(COALESCE(a.ee_kw, 0) / m.population, 3) ELSE 0 END AS ee_per_capita
                FROM '{meta_file.as_posix()}' m
                LEFT JOIN agg a ON m.plz = a.plz
                """,
                [cutoff],
            )
            timelapse_cache[year] = {
                r[0]: {
                    "ee_kw": float(r[1]),
                    "solar_kw": float(r[2]),
                    "wind_kw": float(r[3]),
                    "storage_kwh": float(r[4]),
                    "planned_kw": 0.0,
                    "ee_per_capita": float(r[5]),
                }
                for r in rows
            }

        return {
            "year": year,
            "data_trust": "registerdaten",
            "plz": timelapse_cache[year],
        }

    @app.get("/api/rankings")
    def get_rankings(
        metric: str = Query("ee_per_capita"),
        limit: int = Query(20, ge=1, le=100),
    ) -> dict[str, Any]:
        """Top-PLZ-Rangliste (Energie-Wettbewerb). Bei Pro-Kopf-Werten erst ab 100 Einwohnern."""
        allowed = {
            "ee_per_capita": ("ee_per_capita", "kW/Einw.", True),
            "solar_kw": ("solar_kw", "kW", False),
            "wind_kw": ("wind_kw", "kW", False),
            "storage_kwh": ("storage_kwh", "kWh", False),
            "ee_kw": ("ee_kw", "kW", False),
        }
        if metric not in allowed:
            raise HTTPException(status_code=400, detail=f"Ungültige Metrik. Erlaubt: {list(allowed.keys())}")

        col_name, unit, needs_min_pop = allowed[metric]
        if not summary_file.exists() or not meta_file.exists():
            return {"metric": metric, "unit": unit, "data_trust": "registerdaten", "items": []}

        min_pop_clause = "WHERE m.population >= 100" if needs_min_pop else ""
        rows = _query(
            f"""
            WITH agg AS (
                SELECT
                    plz,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv') THEN capacity_kw ELSE 0 END) AS solar_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='wind' THEN capacity_kw ELSE 0 END) AS wind_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='speicher' THEN storage_kwh ELSE 0 END) AS storage_kwh,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN capacity_kw ELSE 0 END) AS ee_kw
                FROM '{summary_file.as_posix()}'
                GROUP BY plz
            ),
            scored AS (
                SELECT
                    m.plz,
                    m.name,
                    m.population,
                    ROUND(COALESCE(a.ee_kw, 0), 1) AS ee_kw,
                    ROUND(COALESCE(a.solar_kw, 0), 1) AS solar_kw,
                    ROUND(COALESCE(a.wind_kw, 0), 1) AS wind_kw,
                    ROUND(COALESCE(a.storage_kwh, 0), 1) AS storage_kwh,
                    CASE WHEN m.population > 0 THEN ROUND(COALESCE(a.ee_kw, 0) / m.population, 3) ELSE 0 END AS ee_per_capita
                FROM '{meta_file.as_posix()}' m
                LEFT JOIN agg a ON m.plz = a.plz
                {min_pop_clause}
            )
            SELECT plz, name, population, {col_name} AS value
            FROM scored
            WHERE {col_name} > 0
            ORDER BY {col_name} DESC
            LIMIT ?
            """,
            [limit],
        )

        return {
            "metric": metric,
            "unit": unit,
            "data_trust": "registerdaten",
            "items": [
                {
                    "rank": idx + 1,
                    "plz": r[0],
                    "name": r[1],
                    "population": int(r[2]),
                    "value": float(r[3]),
                }
                for idx, r in enumerate(rows)
            ],
        }

    @app.get("/api/map/boundaries")
    def get_map_boundaries() -> FileResponse:
        if not boundaries_file.exists():
            raise HTTPException(status_code=404, detail="PLZ-Geometrien nicht gefunden.")
        return FileResponse(boundaries_file, media_type="application/geo+json")

    return app


app = create_app()