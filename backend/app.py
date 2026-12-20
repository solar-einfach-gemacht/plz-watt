from datetime import date
from pathlib import Path
from typing import Any

import duckdb
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
FRONTEND_DIR = BASE_DIR / "frontend"

META_PARQUET = DATA_DIR / "plz_meta.parquet"
CURRENT_PARQUET = DATA_DIR / "plz_summary.parquet"
MONTHLY_PARQUET = DATA_DIR / "plz_timeseries.parquet"
BOUNDARIES_GEOJSON = DATA_DIR / "plz_boundaries.geojson"

CURRENT_YEAR = date.today().year

# Bundesweite Modell-Annahmen (Volllaststunden & Haushaltsverbrauch)
FLH = {
    "solar": 950.0,
    "balkon_pv": 850.0,
    "wind": 2200.0,
    "biomasse": 5500.0,
    "wasser": 4000.0,
}
HOUSEHOLD_KWH_YEAR = 3200.0
PERSONS_PER_HOUSEHOLD = 2.0

app = FastAPI(title="PLZ-Watt API", version="0.2.0")

if (FRONTEND_DIR / "vendor").exists():
    app.mount("/vendor", StaticFiles(directory=FRONTEND_DIR / "vendor"), name="vendor")

# In-Memory-Caches für blitzschnelle Antworten
CITY_GROUPS: dict[str, dict[str, Any]] = {}
PLZ_TO_CITY: dict[str, str] = {}
TIMELAPSE_CACHE: dict[int, dict[str, Any]] = {}
DE_BENCHMARK_KW_PER_CAPITA: float = 1.9


def _find_file(directory: Path, pattern: str, default: str) -> Path:
    if (directory / default).exists():
        return directory / default
    matches = sorted(directory.glob(pattern))
    return matches[0] if matches else (directory / default)


def _set_data_dir(directory: Path) -> None:
    global DATA_DIR, META_PARQUET, CURRENT_PARQUET, MONTHLY_PARQUET, BOUNDARIES_GEOJSON
    DATA_DIR = directory
    META_PARQUET = _find_file(DATA_DIR, "*meta*.parquet", "plz_meta.parquet")
    CURRENT_PARQUET = _find_file(DATA_DIR, "*summary*.parquet", "plz_summary.parquet")
    MONTHLY_PARQUET = _find_file(DATA_DIR, "*timeseries*.parquet", "plz_timeseries.parquet")
    BOUNDARIES_GEOJSON = _find_file(DATA_DIR, "*.geojson", "plz_boundaries.geojson")


def get_con() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database=":memory:", read_only=False)


def _init_caches() -> None:
    global DE_BENCHMARK_KW_PER_CAPITA
    if not META_PARQUET.exists() or not CURRENT_PARQUET.exists():
        return

    con = get_con()
    try:
        rows = con.execute(
            f"SELECT plz, name, population, area_km2 FROM read_parquet('{META_PARQUET.as_posix()}')"
        ).fetchall()

        # Schritt 1: Prüfen, welche Städte unter gleicher 1. Ziffer >= 8 PLZ haben (Großstädte)
        big_prefixes = (
            "Berlin", "Hamburg", "M?nchen", "K?ln", "Frankfurt am Main",
            "Stuttgart", "D?sseldorf", "Leipzig", "Dortmund", "Essen",
            "Bremen", "Dresden", "Hannover", "N?rnberg", "Duisburg",
            "Bochum", "Wuppertal", "Bielefeld", "Bonn", "M?nster",
        )

        def _norm_city(raw_name: str) -> str:
            s = raw_name.strip()
            for bp in big_prefixes:
                if s == bp or s.startswith(bp + " ") or s.startswith(bp + "-"):
                    return bp
            return s

        by_name_1: dict[tuple[str, str], list[tuple[str, str, int, float]]] = {}
        for plz, name, pop, area in rows:
            if not name or not plz:
                continue
            name_s = _norm_city(name)
            key1 = (name_s, str(plz)[:1])
            by_name_1.setdefault(key1, []).append((str(plz), name_s, int(pop or 0), float(area or 0.0)))

        big_city_keys = {k for k, v in by_name_1.items() if len(v) >= 8}

        # Schritt 2: Gruppieren (Großstädte nach 1. Ziffer, alle anderen nach ersten 2 Ziffern)
        grouped: dict[tuple[str, str], list[tuple[str, str, int, float]]] = {}
        for plz, name, pop, area in rows:
            if not name or not plz:
                continue
            plz_s = str(plz)
            name_s = _norm_city(name)
            if (name_s, plz_s[:1]) in big_city_keys:
                gkey = (plz_s[:1], name_s)
            else:
                gkey = (plz_s[:2], name_s)
            grouped.setdefault(gkey, []).append((plz_s, name_s, int(pop or 0), float(area or 0.0)))

        CITY_GROUPS.clear()
        PLZ_TO_CITY.clear()
        for (prefix, name_s), items in grouped.items():
            if len(items) < 2:
                continue
            city_id = f"{prefix}__{name_s}"
            plz_list = sorted(x[0] for x in items)
            total_pop = sum(x[2] for x in items)
            total_area = round(sum(x[3] for x in items), 2)
            CITY_GROUPS[city_id] = {
                "city_id": city_id,
                "name": name_s,
                "plz_list": plz_list,
                "plz_count": len(plz_list),
                "population": total_pop,
                "area_km2": total_area,
            }
            for p in plz_list:
                PLZ_TO_CITY[p] = city_id

        # Deutschlandweiter Durchschnitt EE kW / Einwohner
        res = con.execute(
            f"""
            WITH tot_ee AS (
                SELECT SUM(capacity_kw) AS kw
                FROM read_parquet('{CURRENT_PARQUET.as_posix()}')
                WHERE status = 'in_betrieb'
                  AND energy_type IN ('solar', 'balkon_pv', 'wind', 'biomasse', 'wasser')
            ),
            tot_pop AS (
                SELECT SUM(population) AS pop
                FROM read_parquet('{META_PARQUET.as_posix()}')
            )
            SELECT kw / NULLIF(pop, 0) FROM tot_ee, tot_pop
            """
        ).fetchone()
        if res and res[0]:
            DE_BENCHMARK_KW_PER_CAPITA = round(float(res[0]), 3)
    finally:
        con.close()


_set_data_dir(DATA_DIR)
_init_caches()


def _build_region_detail(
    con: duckdb.DuckDBPyConnection,
    plz_list: list[str],
    display_plz: str,
    name: str,
    population: int,
    area_km2: float,
    is_city: bool = False,
    city_id: str | None = None,
) -> dict[str, Any]:
    placeholders = ", ".join(f"'{p}'" for p in plz_list)

    cur_rows = con.execute(
        f"""
        SELECT status, energy_type,
               SUM(capacity_kw) AS capacity_kw,
               SUM(storage_kwh) AS storage_kwh,
               SUM(unit_count) AS unit_count
        FROM read_parquet('{CURRENT_PARQUET.as_posix()}')
        WHERE plz IN ({placeholders})
        GROUP BY status, energy_type
        """
    ).fetchall()

    in_betrieb: dict[str, Any] = {}
    in_planung: dict[str, Any] = {}
    for status, etype, kw, kwh, cnt in cur_rows:
        entry = {
            "capacity_kw": round(float(kw or 0.0), 2),
            "storage_kwh": round(float(kwh or 0.0), 2),
            "unit_count": int(cnt or 0),
        }
        if status == "in_betrieb":
            in_betrieb[etype] = entry
        elif status == "in_planung":
            in_planung[etype] = entry

    # Zubau der letzten 12 Monate (ohne Zukunftsdaten)
    cutoff_max = f"{CURRENT_YEAR}-12"
    cutoff_min = f"{CURRENT_YEAR - 1}-01"
    r12_rows = con.execute(
        f"""
        SELECT energy_type, SUM(delta_kw) AS dkw, SUM(delta_count) AS dcnt
        FROM read_parquet('{MONTHLY_PARQUET.as_posix()}')
        WHERE plz IN ({placeholders})
          AND month >= '{cutoff_min}' AND month <= '{cutoff_max}'
        GROUP BY energy_type
        """
    ).fetchall()
    recent_12m = {
        etype: {"delta_kw": round(float(dkw or 0.0), 2), "delta_count": int(dcnt or 0)}
        for etype, dkw, dcnt in r12_rows
    }

    ee_kw = sum(
        in_betrieb.get(k, {}).get("capacity_kw", 0.0)
        for k in ("solar", "balkon_pv", "wind", "biomasse", "wasser")
    )
    kw_per_capita = round(ee_kw / population, 3) if population > 0 else None
    kw_per_km2 = round(ee_kw / area_km2, 2) if area_km2 > 0 else None

    result: dict[str, Any] = {
        "data_trust": "registerdaten",
        "plz": display_plz,
        "name": name,
        "is_city": is_city,
        "meta": {"population": population, "area_km2": round(area_km2, 2)},
        "in_betrieb": in_betrieb,
        "in_planung": in_planung,
        "recent_12m": recent_12m,
        "fingerprint": {
            "kw_per_capita": kw_per_capita,
            "kw_per_km2": kw_per_km2,
            "benchmarks_de": {"kw_per_capita": DE_BENCHMARK_KW_PER_CAPITA},
        },
    }

    if is_city and city_id:
        result["city_id"] = city_id
        result["plz_list"] = plz_list
        result["plz_count"] = len(plz_list)
    elif len(plz_list) == 1 and plz_list[0] in PLZ_TO_CITY:
        cid = PLZ_TO_CITY[plz_list[0]]
        cg = CITY_GROUPS[cid]
        result["city_group"] = {
            "city_id": cid,
            "name": cg["name"],
            "plz_count": cg["plz_count"],
        }

    return result


def _build_region_model(detail: dict[str, Any]) -> dict[str, Any]:
    ib = detail.get("in_betrieb", {})
    pop = detail.get("meta", {}).get("population", 0) or 0

    solar_mwh = (
        ib.get("solar", {}).get("capacity_kw", 0.0) * FLH["solar"]
        + ib.get("balkon_pv", {}).get("capacity_kw", 0.0) * FLH["balkon_pv"]
    ) / 1000.0
    wind_mwh = (ib.get("wind", {}).get("capacity_kw", 0.0) * FLH["wind"]) / 1000.0
    bio_mwh = (ib.get("biomasse", {}).get("capacity_kw", 0.0) * FLH["biomasse"]) / 1000.0
    water_mwh = (ib.get("wasser", {}).get("capacity_kw", 0.0) * FLH["wasser"]) / 1000.0
    total_mwh = solar_mwh + wind_mwh + bio_mwh + water_mwh

    households = pop / PERSONS_PER_HOUSEHOLD if pop > 0 else 0.0
    demand_hh_mwh = (households * HOUSEHOLD_KWH_YEAR) / 1000.0
    cov_pct = round((total_mwh / demand_hh_mwh) * 100.0, 1) if demand_hh_mwh > 0 else None

    storage_kwh = ib.get("speicher", {}).get("storage_kwh", 0.0)
    daily_hh_kwh = HOUSEHOLD_KWH_YEAR / 365.0

    return {
        "data_trust": "modelliert",
        "estimated_generation_mwh": {
            "solar_total": round(solar_mwh, 1),
            "wind": round(wind_mwh, 1),
            "biomasse": round(bio_mwh, 1),
            "wasser": round(water_mwh, 1),
            "total": round(total_mwh, 1),
        },
        "estimated_demand_mwh": {
            "households_only": round(demand_hh_mwh, 1),
        },
        "household_equivalents": {
            "solar_households": int(round((solar_mwh * 1000.0) / HOUSEHOLD_KWH_YEAR)),
            "wind_households": int(round((wind_mwh * 1000.0) / HOUSEHOLD_KWH_YEAR)),
            "storage_households_24h": int(round(storage_kwh / daily_hh_kwh)),
        },
        "annual_coverage_households_pct": cov_pct,
        "disclaimer": (
            "Modellschätzung auf Basis bundesweiter Volllaststunden (Solar 950 h, Wind 2.200 h) "
            "und 3.200 kWh/Haushalt. Reine Jahresbilanz – keine stündliche Versorgungssicherheit."
        ),
    }


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/help")
def serve_help():
    return FileResponse(FRONTEND_DIR / "help.html")


@app.get("/api/meta")
def get_meta():
    updated = "lokal"
    if CURRENT_PARQUET.exists():
        ts = CURRENT_PARQUET.stat().st_mtime
        updated = date.fromtimestamp(ts).strftime("%d.%m.%Y")
    return {
        "app": "PLZ-Watt",
        "version": "0.2.0",
        "data_trust": "registerdaten",
        "data_updated": updated,
        "timelapse_max_year": CURRENT_YEAR,
    }


@app.get("/api/map/boundaries")
def get_boundaries():
    if not BOUNDARIES_GEOJSON.exists():
        raise HTTPException(status_code=404, detail="PLZ-Grenzen nicht gefunden.")
    return FileResponse(BOUNDARIES_GEOJSON, media_type="application/geo+json")


@app.get("/api/map/summary")
def get_map_summary():
    con = get_con()
    try:
        rows = con.execute(
            f"""
            WITH agg AS (
                SELECT
                    plz,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv') THEN capacity_kw ELSE 0 END) AS solar_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='wind' THEN capacity_kw ELSE 0 END) AS wind_kw,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type='speicher' THEN storage_kwh ELSE 0 END) AS storage_kwh,
                    SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN capacity_kw ELSE 0 END) AS ee_kw,
                    SUM(CASE WHEN status='in_planung' THEN capacity_kw ELSE 0 END) AS planned_kw
                FROM read_parquet('{CURRENT_PARQUET.as_posix()}')
                GROUP BY plz
            )
            SELECT m.plz, m.population,
                   COALESCE(a.solar_kw, 0),
                   COALESCE(a.wind_kw, 0),
                   COALESCE(a.storage_kwh, 0),
                   COALESCE(a.ee_kw, 0),
                   COALESCE(a.planned_kw, 0)
            FROM read_parquet('{META_PARQUET.as_posix()}') m
            LEFT JOIN agg a ON m.plz = a.plz
            """
        ).fetchall()
        out = {}
        for plz, pop, solar, wind, stor, ee, planned in rows:
            ee_cap = round(float(ee) / float(pop), 3) if pop and pop > 0 else 0.0
            out[str(plz)] = {
                "ee_per_capita": ee_cap,
                "solar_kw": round(float(solar), 1),
                "wind_kw": round(float(wind), 1),
                "storage_kwh": round(float(stor), 1),
                "planned_kw": round(float(planned), 1),
            }
        return JSONResponse(out)
    finally:
        con.close()


@app.get("/api/map/timelapse")
def get_timelapse(year: int = Query(..., ge=2000, le=2035)):
    year = min(year, CURRENT_YEAR)
    if year in TIMELAPSE_CACHE:
        return TIMELAPSE_CACHE[year]

    con = get_con()
    try:
        cutoff = f"{year}-12"
        rows = con.execute(
            f"""
            WITH agg AS (
                SELECT
                    plz,
                    SUM(CASE WHEN energy_type IN ('solar','balkon_pv') THEN delta_kw ELSE 0 END) AS solar_kw,
                    SUM(CASE WHEN energy_type='wind' THEN delta_kw ELSE 0 END) AS wind_kw,
                    SUM(CASE WHEN energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN delta_kw ELSE 0 END) AS ee_kw
                FROM read_parquet('{MONTHLY_PARQUET.as_posix()}')
                WHERE month <= '{cutoff}'
                GROUP BY plz
            )
            SELECT m.plz, m.population,
                   GREATEST(COALESCE(a.solar_kw, 0), 0),
                   GREATEST(COALESCE(a.wind_kw, 0), 0),
                   GREATEST(COALESCE(a.ee_kw, 0), 0)
            FROM read_parquet('{META_PARQUET.as_posix()}') m
            LEFT JOIN agg a ON m.plz = a.plz
            """
        ).fetchall()
        plz_map = {}
        for plz, pop, solar, wind, ee in rows:
            ee_cap = round(float(ee) / float(pop), 3) if pop and pop > 0 else 0.0
            plz_map[str(plz)] = {
                "ee_per_capita": ee_cap,
                "solar_kw": round(float(solar), 1),
                "wind_kw": round(float(wind), 1),
                "storage_kwh": 0.0,
                "planned_kw": 0.0,
            }
        payload = {"year": year, "plz": plz_map}
        TIMELAPSE_CACHE[year] = payload
        return payload
    finally:
        con.close()


@app.get("/api/search")
def search_regions(q: str = Query(..., min_length=1)):
    q_clean = q.strip().lower()
    results: list[dict[str, Any]] = []

    # 1. Passende Gesamtstädte zuerst anzeigen
    city_matches = [
        c for c in CITY_GROUPS.values()
        if q_clean in c["name"].lower()
    ]
    city_matches.sort(key=lambda c: (not c["name"].lower().startswith(q_clean), -c["population"]))
    for c in city_matches[:4]:
        results.append({
            "type": "city",
            "city_id": c["city_id"],
            "plz": f"{c['plz_count']} PLZ",
            "name": c["name"],
            "population": c["population"],
            "plz_count": c["plz_count"],
        })

    # 2. Einzelne PLZ-Treffer anhängen
    con = get_con()
    try:
        rows = con.execute(
            f"""
            SELECT plz, name, population
            FROM read_parquet('{META_PARQUET.as_posix()}')
            WHERE plz LIKE ? OR LOWER(name) LIKE ?
            ORDER BY
                CASE WHEN plz LIKE ? THEN 0 ELSE 1 END,
                population DESC
            LIMIT 12
            """,
            [f"{q_clean}%", f"%{q_clean}%", f"{q_clean}%"],
        ).fetchall()
        for plz, name, pop in rows:
            results.append({
                "type": "plz",
                "plz": str(plz),
                "name": name or "",
                "population": int(pop or 0),
            })
        return results
    finally:
        con.close()


@app.get("/api/plz/{plz}")
def get_plz_detail(plz: str):
    con = get_con()
    try:
        meta = con.execute(
            f"SELECT plz, name, population, area_km2 FROM read_parquet('{META_PARQUET.as_posix()}') WHERE plz = ?",
            [plz],
        ).fetchone()
        if not meta:
            raise HTTPException(status_code=404, detail=f"PLZ {plz} nicht gefunden.")
        return _build_region_detail(
            con, [str(meta[0])], str(meta[0]), meta[1] or "", int(meta[2] or 0), float(meta[3] or 0.0)
        )
    finally:
        con.close()


@app.get("/api/plz/{plz}/timeline")
def get_plz_timeline(plz: str):
    con = get_con()
    try:
        rows = con.execute(
            f"""
            SELECT month, energy_type, SUM(delta_kw) AS dkw, SUM(delta_count) AS dcnt
            FROM read_parquet('{MONTHLY_PARQUET.as_posix()}')
            WHERE plz = ? AND month <= '{CURRENT_YEAR}-12'
            GROUP BY month, energy_type
            ORDER BY month ASC
            """,
            [plz],
        ).fetchall()
        return {
            "plz": plz,
            "events": [
                {"month": m, "energy_type": e, "delta_kw": round(float(kw or 0.0), 2), "delta_count": int(c or 0)}
                for m, e, kw, c in rows
            ],
        }
    finally:
        con.close()


@app.get("/api/plz/{plz}/model")
def get_plz_model(plz: str):
    detail = get_plz_detail(plz)
    return _build_region_model(detail)


@app.get("/api/city/{city_id}")
def get_city_detail(city_id: str):
    cg = CITY_GROUPS.get(city_id)
    if not cg:
        raise HTTPException(status_code=404, detail=f"Stadt {city_id} nicht gefunden.")
    con = get_con()
    try:
        return _build_region_detail(
            con,
            cg["plz_list"],
            f"{cg['plz_count']} PLZ",
            cg["name"],
            cg["population"],
            cg["area_km2"],
            is_city=True,
            city_id=city_id,
        )
    finally:
        con.close()


@app.get("/api/city/{city_id}/timeline")
def get_city_timeline(city_id: str):
    cg = CITY_GROUPS.get(city_id)
    if not cg:
        raise HTTPException(status_code=404, detail=f"Stadt {city_id} nicht gefunden.")
    placeholders = ", ".join(f"'{p}'" for p in cg["plz_list"])
    con = get_con()
    try:
        rows = con.execute(
            f"""
            SELECT month, energy_type, SUM(delta_kw) AS dkw, SUM(delta_count) AS dcnt
            FROM read_parquet('{MONTHLY_PARQUET.as_posix()}')
            WHERE plz IN ({placeholders}) AND month <= '{CURRENT_YEAR}-12'
            GROUP BY month, energy_type
            ORDER BY month ASC
            """
        ).fetchall()
        return {
            "city_id": city_id,
            "events": [
                {"month": m, "energy_type": e, "delta_kw": round(float(kw or 0.0), 2), "delta_count": int(c or 0)}
                for m, e, kw, c in rows
            ],
        }
    finally:
        con.close()


@app.get("/api/city/{city_id}/model")
def get_city_model(city_id: str):
    detail = get_city_detail(city_id)
    return _build_region_model(detail)


@app.get("/api/rankings")
def get_rankings(
    metric: str = Query("ee_per_capita"),
    limit: int = Query(20, ge=1, le=100),
):
    con = get_con()
    try:
        if metric == "ee_per_capita":
            expr = "SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv','wind','biomasse','wasser') THEN capacity_kw ELSE 0 END) / NULLIF(m.population, 0)"
            where_extra = "AND m.population >= 100"
        elif metric == "solar_kw":
            expr = "SUM(CASE WHEN status='in_betrieb' AND energy_type IN ('solar','balkon_pv') THEN capacity_kw ELSE 0 END)"
            where_extra = ""
        elif metric == "wind_kw":
            expr = "SUM(CASE WHEN status='in_betrieb' AND energy_type='wind' THEN capacity_kw ELSE 0 END)"
            where_extra = ""
        elif metric == "storage_kwh":
            expr = "SUM(CASE WHEN status='in_betrieb' AND energy_type='speicher' THEN storage_kwh ELSE 0 END)"
            where_extra = ""
        else:
            raise HTTPException(status_code=400, detail="Unbekannte Kennzahl.")

        rows = con.execute(
            f"""
            SELECT m.plz, m.name, m.population, {expr} AS val
            FROM read_parquet('{META_PARQUET.as_posix()}') m
            JOIN read_parquet('{CURRENT_PARQUET.as_posix()}') c ON m.plz = c.plz
            WHERE 1=1 {where_extra}
            GROUP BY m.plz, m.name, m.population
            HAVING val > 0
            ORDER BY val DESC
            LIMIT ?
            """,
            [limit],
        ).fetchall()

        return {
            "data_trust": "registerdaten",
            "metric": metric,
            "items": [
                {
                    "rank": idx + 1,
                    "plz": str(plz),
                    "name": name or "",
                    "population": int(pop or 0),
                    "value": round(float(val or 0.0), 2),
                }
                for idx, (plz, name, pop, val) in enumerate(rows)
            ],
        }
    finally:
        con.close()


def create_app(data_dir: Path | str | None = None) -> FastAPI:
    if data_dir is not None:
        _set_data_dir(Path(data_dir))
        TIMELAPSE_CACHE.clear()
        _init_caches()
    return app