"""Tests für die Geo- & Zensus-Pipeline mit künstlichen Mini-Geodaten."""

import zipfile
from pathlib import Path

import duckdb
import geopandas as gpd
from shapely.geometry import box

from pipeline.geo_pipeline import run_geo_pipeline


def test_geo_pipeline_spatial_join_and_outputs(tmp_path: Path) -> None:
    # 1. Künstliches PLZ-Polygon (in EPSG:3035 erstellt, dann als WGS84 GeoJSON gespeichert)
    poly_3035 = box(4337000, 2689000, 4338000, 2690000)  # 1 km x 1 km = 1.0 km²
    gdf = gpd.GeoDataFrame(
        {"plz": ["26345"], "note": ["26345 Bockhorn"]},
        geometry=[poly_3035],
        crs="EPSG:3035",
    ).to_crs("EPSG:4326")

    plz_geojson = tmp_path / "plz_raw.geojson"
    gdf.to_file(plz_geojson, driver="GeoJSON")

    # 2. Künstliches Zensus-100m-ZIP (2 Punkte innerhalb, 1 Punkt außerhalb)
    zensus_csv = (
        "GITTER_ID_100m;x_mp_100m;y_mp_100m;Einwohner\n"
        "A;4337150;2689150;100\n"
        "B;4337550;2689550;250\n"
        "C;4400000;2700000;999\n"
    )
    zensus_zip = tmp_path / "zensus.zip"
    with zipfile.ZipFile(zensus_zip, "w") as zf:
        zf.writestr("Zensus2022_Bevoelkerungszahl_100m-Gitter.csv", zensus_csv.encode("utf-8"))

    out_dir = tmp_path / "out"
    result = run_geo_pipeline(plz_geojson, zensus_zip, out_dir)

    assert result["total_plz"] == 1
    assert result["total_pop"] == 350

    con = duckdb.connect()
    row = con.execute(
        f"SELECT plz, name, population, area_km2 FROM '{result['meta_path'].as_posix()}'"
    ).fetchone()
    con.close()

    assert row[0] == "26345"
    assert row[1] == "Bockhorn"
    assert row[2] == 350
    assert 0.99 <= row[3] <= 1.01
    assert result["boundaries_path"].exists()