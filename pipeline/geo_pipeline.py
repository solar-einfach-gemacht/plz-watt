"""
RegioStrom – Geo- & Strukturdaten-Pipeline (Stufe M2)
Verarbeitet deutsche PLZ-Polygone (OSM) und Zensus-2022-100m-Gitterdaten zu:
1. data/processed/plz_meta.parquet (Ortsname, Einwohner, Fläche, Mittelpunkt)
2. data/processed/plz_boundaries.geojson (vereinfachte PLZ-Umrisse für die Karte)
"""

from __future__ import annotations

import argparse
import re
import time
import zipfile
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd


def _clean_ort_name(note: str | None, plz: str) -> str:
    """Entfernt eine vorangestellte PLZ aus dem OSM-Feld 'note' (z. B. '01067 Dresden' -> 'Dresden')."""
    if not note or not isinstance(note, str):
        return ""
    cleaned = re.sub(rf"^{re.escape(plz)}\s*", "", note.strip())
    return cleaned.strip()


def _load_zensus_100m(zensus_zip: Path) -> pd.DataFrame:
    """Liest das 100m-Einwohnergitter aus dem Zensus-2022-ZIP."""
    with zipfile.ZipFile(zensus_zip, "r") as zf:
        target = None
        for name in zf.namelist():
            if "100m" in name.lower() and name.lower().endswith(".csv"):
                target = name
                break
        if not target:
            raise FileNotFoundError("Keine 100m-Gitter-CSV im Zensus-ZIP gefunden.")

        print(f"Lese Zensus-Gitter: {target}...", flush=True)
        with zf.open(target) as f:
            df = pd.read_csv(
                f,
                sep=";",
                usecols=["x_mp_100m", "y_mp_100m", "Einwohner"],
            )

    df["Einwohner"] = pd.to_numeric(df["Einwohner"], errors="coerce")
    df = df.dropna(subset=["x_mp_100m", "y_mp_100m", "Einwohner"])
    df = df[df["Einwohner"] > 0].copy()
    return df


def run_geo_pipeline(
    plz_geojson: Path,
    zensus_zip: Path,
    output_dir: Path,
    mastr_summary: Path | None = None,
    simplify_tolerance: float = 0.001,
) -> dict:
    """Führt die komplette Geo-Pipeline aus."""
    t0 = time.time()
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_path = output_dir / "plz_meta.parquet"
    boundaries_path = output_dir / "plz_boundaries.geojson"

    print(f"Lese PLZ-Geometrien aus {plz_geojson}...", flush=True)
    gdf = gpd.read_file(plz_geojson)
    gdf["plz"] = gdf["plz"].astype(str).str.strip().str.zfill(5)

    # Sicherstellen, dass jede PLZ nur einmal vorkommt (falls Multipolygone getrennt waren)
    if gdf["plz"].duplicated().any():
        gdf = gdf.dissolve(by="plz", aggfunc="first").reset_index()

    gdf["name"] = [
        _clean_ort_name(note, plz)
        for note, plz in zip(gdf.get("note", [""] * len(gdf)), gdf["plz"])
    ]

    # Projektion nach EPSG:3035 (ETRS89 LAEA Europe) für exakte Fläche & Zensus-Join
    if gdf.crs is None:
        gdf = gdf.set_crs("EPSG:4326")
    gdf_3035 = gdf.to_crs("EPSG:3035")

    # Fläche in km² und Mittelpunkt (in WGS84 / EPSG:4326 für Wetter-APIs)
    gdf["area_km2"] = (gdf_3035.geometry.area / 1_000_000.0).round(3)
    centroids_wgs84 = gdf_3035.geometry.centroid.to_crs("EPSG:4326")
    gdf["center_lat"] = centroids_wgs84.y.round(5)
    gdf["center_lon"] = centroids_wgs84.x.round(5)

    # Zensus 2022 100m-Gitter laden und räumlich mit PLZ verschneiden
    zensus_df = _load_zensus_100m(zensus_zip)
    print(f"  -> {len(zensus_df):,} bewohnte 100m-Gitterzellen geladen. Ordne PLZ zu...", flush=True)

    points_gdf = gpd.GeoDataFrame(
        zensus_df[["Einwohner"]],
        geometry=gpd.points_from_xy(zensus_df["x_mp_100m"], zensus_df["y_mp_100m"]),
        crs="EPSG:3035",
    )

    joined = gpd.sjoin(
        points_gdf,
        gdf_3035[["plz", "geometry"]],
        how="inner",
        predicate="within",
    )
    pop_per_plz = joined.groupby("plz")["Einwohner"].sum().round().astype(int)

    gdf["population"] = gdf["plz"].map(pop_per_plz).fillna(0).astype(int)

    # 1. Metadaten als Parquet speichern
    meta_df = gdf[["plz", "name", "population", "area_km2", "center_lat", "center_lon"]].sort_values("plz")
    con = duckdb.connect()
    con.register("meta_df", meta_df)
    con.execute(
        f"COPY meta_df TO '{meta_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )

    # 2. Vereinfachte PLZ-Umrisse für die Karte speichern (schlankes GeoJSON)
    boundaries_gdf = gdf[["plz", "name", "geometry"]].to_crs("EPSG:4326").copy()
    boundaries_gdf["geometry"] = boundaries_gdf.geometry.simplify(
        tolerance=simplify_tolerance, preserve_topology=True
    )
    boundaries_gdf.to_file(boundaries_path, driver="GeoJSON")

    # Plausibilitätscheck
    total_plz = len(meta_df)
    total_pop = int(meta_df["population"].sum())
    print(f"\nFertig in {time.time() - t0:.1f} Sekunden!")
    print(f"--- Plausibilitätscheck Geodaten ---")
    print(f"  PLZ-Gebiete : {total_plz:,}")
    print(f"  Einwohner DE: {total_pop:,} (Zensus 2022)")
    print(f"  Dateigrößen : {meta_path.name} ({meta_path.stat().st_size / 1024:.1f} KB), "
          f"{boundaries_path.name} ({boundaries_path.stat().st_size / 1024 / 1024:.2f} MB)")

    # Abgleich mit MaStR-Daten (falls vorhanden)
    missing_plz: list[str] = []
    if mastr_summary and mastr_summary.exists():
        mastr_plz = {
            r[0]
            for r in con.execute(
                f"SELECT DISTINCT plz FROM '{mastr_summary.as_posix()}'"
            ).fetchall()
        }
        geo_plz = set(meta_df["plz"])
        missing_plz = sorted(mastr_plz - geo_plz)
        matched = len(mastr_plz) - len(missing_plz)
        pct = (matched / len(mastr_plz) * 100.0) if mastr_plz else 100.0
        print(f"  MaStR-Abgleich: {matched:,} von {len(mastr_plz):,} PLZ haben eine Geometrie ({pct:.2f}%)")
        if missing_plz:
            print(f"  Fehlende PLZ ({len(missing_plz)}, meist Postfach-/Großempfänger-PLZ): {missing_plz[:10]}")

    con.close()
    return {
        "total_plz": total_plz,
        "total_pop": total_pop,
        "meta_path": meta_path,
        "boundaries_path": boundaries_path,
        "missing_plz": missing_plz,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="RegioStrom Geo- & Strukturdaten-Pipeline")
    parser.add_argument("--plz", default=Path("data/raw/plz_raw.geojson"), type=Path)
    parser.add_argument("--zensus", default=Path("data/raw/zensus_bevoelkerung.zip"), type=Path)
    parser.add_argument("--out", default=Path("data/processed"), type=Path)
    parser.add_argument("--mastr", default=Path("data/processed/plz_summary.parquet"), type=Path)
    args = parser.parse_args()
    run_geo_pipeline(args.plz, args.zensus, args.out, args.mastr)


if __name__ == "__main__":
    main()