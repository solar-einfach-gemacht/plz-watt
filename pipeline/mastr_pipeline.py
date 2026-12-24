"""
PLZ-Watt – MaStR-Pipeline (Stufe M1, Turbo-Version)
Liest den offiziellen MaStR-Gesamtdatenexport (ZIP mit UTF-16-XMLs) speicherschonend ein,
bereinigt die Daten und erzeugt kompakte Parquet-Dateien pro PLZ, Energieträger und Monat.
"""

from __future__ import annotations

import argparse
import csv
import re
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Iterator

import duckdb
from lxml import etree

# Zuordnung: Dateipräfix im MaStR-ZIP -> (XML-Elementname, interner Energieträger)
UNIT_SOURCES = {
    "EinheitenSolar": ("EinheitSolar", "solar"),
    "EinheitenWind": ("EinheitWind", "wind"),
    "EinheitenBiomasse": ("EinheitBiomasse", "biomasse"),
    "EinheitenWasser": ("EinheitWasser", "wasser"),
    "EinheitenStromSpeicher": ("EinheitStromSpeicher", "speicher"),
}

PLZ_REGEX = re.compile(r"^\d{5}$")


def _clear_element(elem: etree._Element) -> None:
    """Gibt den Arbeitsspeicher für das aktuelle und alle vorherigen XML-Elemente frei."""
    elem.clear()
    parent = elem.getparent()
    if parent is not None:
        while elem.getprevious() is not None:
            del parent[0]


def _get_text(elem: etree._Element, tag: str) -> str | None:
    """Liest den Text eines Kind-Elements sicher aus."""
    child = elem.find(tag)
    if child is not None and child.text:
        return child.text.strip()
    return None


def _parse_float(value: str | None) -> float:
    if not value:
        return 0.0
    try:
        return float(value.replace(",", "."))
    except ValueError:
        return 0.0


def _map_status(status_text: str | None) -> str:
    """Übersetzt den MaStR-Betriebsstatus-Text in einheitliche interne Codes."""
    if not status_text:
        return "unbekannt"
    text = status_text.lower()
    if "in betrieb" in text:
        return "in_betrieb"
    if "planung" in text:
        return "in_planung"
    if "endgültig stillgelegt" in text or "endgueltig stillgelegt" in text:
        return "stillgelegt"
    if "vorübergehend stillgelegt" in text or "voruebergehend stillgelegt" in text:
        return "voruebergehend_stillgelegt"
    return "sonstige"


def _load_catalog(zf: zipfile.ZipFile) -> dict[str, str]:
    """Liest Katalogwerte.xml (ID -> Text) aus dem ZIP."""
    catalog: dict[str, str] = {}
    for name in zf.namelist():
        if Path(name).name.lower() == "katalogwerte.xml":
            with zf.open(name) as f:
                context = etree.iterparse(f, events=("end",), tag="Katalogwert")
                for _, elem in context:
                    cid = _get_text(elem, "Id")
                    wert = _get_text(elem, "Wert")
                    if cid and wert:
                        catalog[cid] = wert
                    _clear_element(elem)
            break
    return catalog


def _load_storage_capacities(zf: zipfile.ZipFile) -> dict[str, float]:
    """Liest nutzbare Speicherkapazitäten (kWh) aus AnlagenStromSpeicher*.xml je Einheit-MaStR-Nr."""
    capacities: dict[str, float] = {}
    for name in zf.namelist():
        filename = Path(name).name
        if filename.startswith("AnlagenStromSpeicher") and filename.endswith(".xml"):
            with zf.open(name) as f:
                context = etree.iterparse(f, events=("end",), tag="AnlageStromSpeicher")
                for _, elem in context:
                    kwh = _parse_float(_get_text(elem, "NutzbareSpeicherkapazitaet"))
                    linked = _get_text(elem, "VerknuepfteEinheitenMaStRNummern")
                    if kwh > 0 and linked:
                        unit_ids = [u.strip() for u in linked.split(",") if u.strip()]
                        if unit_ids:
                            share_kwh = kwh / len(unit_ids)
                            for uid in unit_ids:
                                capacities[uid] = capacities.get(uid, 0.0) + share_kwh
                    _clear_element(elem)
    return capacities


def _iter_units_from_zip(
    zf: zipfile.ZipFile,
    catalog: dict[str, str],
    storage_kwh_map: dict[str, float],
) -> Iterator[tuple]:
    """Streamt alle relevanten Einheiten bereinigt aus dem MaStR-ZIP."""
    seen_ids: set[str] = set()

    for name in sorted(zf.namelist()):
        filename = Path(name).name
        if not filename.endswith(".xml"):
            continue

        matched_source = None
        for prefix, info in UNIT_SOURCES.items():
            if filename.startswith(prefix):
                matched_source = info
                break
        if not matched_source:
            continue

        tag_name, base_energy_type = matched_source
        print(f"Lese {filename} ({base_energy_type})...", flush=True)

        with zf.open(name) as f:
            context = etree.iterparse(f, events=("end",), tag=tag_name)
            for _, elem in context:
                mastr_nr = _get_text(elem, "EinheitMastrNummer")
                if not mastr_nr or mastr_nr in seen_ids:
                    _clear_element(elem)
                    continue
                seen_ids.add(mastr_nr)

                plz = _get_text(elem, "Postleitzahl")
                if not plz or not PLZ_REGEX.match(plz):
                    _clear_element(elem)
                    continue

                brutto_kw = _parse_float(_get_text(elem, "Bruttoleistung"))
                netto_kw = _parse_float(_get_text(elem, "Nettonennleistung"))
                capacity_kw = brutto_kw if brutto_kw > 0 else netto_kw

                # Plausibilitätsfilter (keine negativen oder extrem unplausiblen Werte > 5 GW)
                if capacity_kw <= 0 or capacity_kw > 5_000_000:
                    _clear_element(elem)
                    continue

                status_id = _get_text(elem, "EinheitBetriebsstatus")
                status = _map_status(catalog.get(status_id or ""))

                energy_type = base_energy_type
                if base_energy_type == "solar":
                    art_id = _get_text(elem, "ArtDerSolaranlage")
                    art_text = catalog.get(art_id or "", "").lower()
                    if "steckerfertig" in art_text or "balkon" in art_text:
                        energy_type = "balkon_pv"

                storage_kwh = storage_kwh_map.get(mastr_nr, 0.0) if base_energy_type == "speicher" else 0.0
                if base_energy_type == "speicher":
                    # Tippfehler-Filter: Wh statt kWh (Faktor 1000) korrigieren, extreme Ausreisser abfangen
                    if storage_kwh >= 500.0 and capacity_kw > 0:
                        ratio_h = storage_kwh / capacity_kw
                        if ratio_h > 100.0 and 0.1 <= (ratio_h / 1000.0) <= 50.0:
                            storage_kwh = round(storage_kwh / 1000.0, 3)
                        elif ratio_h > 500.0:
                            storage_kwh = 0.0
                    ref_val = storage_kwh if storage_kwh > 0 else capacity_kw
                    if ref_val < 100.0:
                        energy_type = "heimspeicher"
                    elif ref_val < 1000.0:
                        energy_type = "gewerbespeicher"
                    else:
                        energy_type = "grossspeicher"

                inbetriebnahme = _get_text(elem, "Inbetriebnahmedatum")
                geplant = _get_text(elem, "GeplantesInbetriebnahmedatum")
                stilllegung = _get_text(elem, "DatumEndgueltigeStilllegung")

                start_month = (inbetriebnahme or geplant or "")[:7]
                end_month = (stilllegung or "")[:7]

                yield (
                    mastr_nr,
                    plz,
                    energy_type,
                    status,
                    capacity_kw,
                    storage_kwh,
                    start_month,
                    end_month,
                )
                _clear_element(elem)


def run_pipeline(zip_path: Path, output_dir: Path) -> dict:
    """Führt die komplette MaStR-Pipeline aus und schreibt die Parquet-Dateien."""
    t0 = time.time()
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "plz_summary.parquet"
    timeseries_path = output_dir / "plz_timeseries.parquet"

    total_rows = 0
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_csv = Path(tmpdir) / "units.csv"

        with zipfile.ZipFile(zip_path, "r") as zf:
            print("Lade Katalogwerte...", flush=True)
            catalog = _load_catalog(zf)
            print(f"  -> {len(catalog)} Katalogwerte geladen.", flush=True)

            print("Lade Speicherkapazitäten...", flush=True)
            storage_kwh_map = _load_storage_capacities(zf)
            print(f"  -> {len(storage_kwh_map):,} Speicher-Kapazitäten geladen.", flush=True)

            with tmp_csv.open("w", newline="", encoding="utf-8", buffering=1024 * 1024) as f_out:
                writer = csv.writer(f_out)
                writer.writerow(
                    [
                        "mastr_nr",
                        "plz",
                        "energy_type",
                        "status",
                        "capacity_kw",
                        "storage_kwh",
                        "start_month",
                        "end_month",
                    ]
                )
                for row in _iter_units_from_zip(zf, catalog, storage_kwh_map):
                    writer.writerow(row)
                    total_rows += 1

        print(f"\nXML-Einlesen fertig: {total_rows:,} gültige Einheiten in {time.time() - t0:.1f}s.", flush=True)
        print("Aggregiere mit DuckDB und schreibe Parquet-Dateien...", flush=True)

        con = duckdb.connect(database=":memory:")
        con.execute(
            f"""
            CREATE VIEW units AS
            SELECT
                mastr_nr,
                plz,
                energy_type,
                status,
                capacity_kw,
                storage_kwh,
                NULLIF(start_month, '') AS start_month,
                NULLIF(end_month, '') AS end_month
            FROM read_csv(
                '{tmp_csv.as_posix()}',
                header=true,
                columns={{
                    'mastr_nr': 'VARCHAR',
                    'plz': 'VARCHAR',
                    'energy_type': 'VARCHAR',
                    'status': 'VARCHAR',
                    'capacity_kw': 'DOUBLE',
                    'storage_kwh': 'DOUBLE',
                    'start_month': 'VARCHAR',
                    'end_month': 'VARCHAR'
                }}
            )
            """
        )

        # 1. Aktueller Bestand pro PLZ, Energieträger und Status
        con.execute(
            f"""
            COPY (
                SELECT
                    plz,
                    energy_type,
                    status,
                    ROUND(SUM(capacity_kw), 3) AS capacity_kw,
                    ROUND(SUM(storage_kwh), 3) AS storage_kwh,
                    COUNT(*) AS unit_count
                FROM units
                GROUP BY plz, energy_type, status
                ORDER BY plz, energy_type, status
            ) TO '{summary_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
            """
        )

        # 2. Monatliche Veränderungen (Zugänge & Stilllegungen) für Zeitraffer ab 2000
        con.execute(
            f"""
            COPY (
                WITH events AS (
                    SELECT
                        plz,
                        CASE WHEN start_month < '2000-01' THEN '1999-12' ELSE start_month END AS month,
                        energy_type,
                        capacity_kw AS delta_kw,
                        storage_kwh AS delta_kwh,
                        1 AS delta_count
                    FROM units
                    WHERE status IN ('in_betrieb', 'stillgelegt', 'voruebergehend_stillgelegt')
                      AND start_month IS NOT NULL

                    UNION ALL

                    SELECT
                        plz,
                        end_month AS month,
                        energy_type,
                        -capacity_kw AS delta_kw,
                        -storage_kwh AS delta_kwh,
                        -1 AS delta_count
                    FROM units
                    WHERE status = 'stillgelegt'
                      AND end_month IS NOT NULL
                      AND end_month >= '2000-01'
                )
                SELECT
                    plz,
                    month,
                    energy_type,
                    ROUND(SUM(delta_kw), 3) AS delta_kw,
                    ROUND(SUM(delta_kwh), 3) AS delta_kwh,
                    SUM(delta_count) AS delta_count
                FROM events
                GROUP BY plz, month, energy_type
                ORDER BY plz, month, energy_type
            ) TO '{timeseries_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)
            """
        )

        # Plausibilitätscheck: Deutschland-Summen (in Betrieb)
        totals = con.execute(
            """
            SELECT
                energy_type,
                ROUND(SUM(capacity_kw) / 1000000.0, 3) AS gw,
                ROUND(SUM(storage_kwh) / 1000000.0, 3) AS gwh,
                COUNT(*) AS count
            FROM units
            WHERE status = 'in_betrieb'
            GROUP BY energy_type
            ORDER BY gw DESC
            """
        ).fetchall()

        print(f"\nFertig in {time.time() - t0:.1f} Sekunden!")
        print("\n--- Plausibilitätscheck Deutschland (Status: in_betrieb) ---")
        for etype, gw, gwh, cnt in totals:
            extra = f" | {gwh:.3f} GWh" if etype in ("speicher", "heimspeicher", "gewerbespeicher", "grossspeicher") else ""
            print(f"  {etype:12s}: {gw:8.3f} GW{extra} ({cnt:,} Anlagen)")

        con.close()

    return {
        "total_rows": total_rows,
        "summary_path": summary_path,
        "timeseries_path": timeseries_path,
        "totals_in_betrieb": totals,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="PLZ-Watt MaStR-Pipeline")
    parser.add_argument("--zip", required=True, type=Path, help="Pfad zur MaStR-Gesamtdatenexport-ZIP")
    parser.add_argument(
        "--out",
        default=Path("data/processed"),
        type=Path,
        help="Zielordner für Parquet-Dateien (Standard: data/processed)",
    )
    args = parser.parse_args()
    run_pipeline(args.zip, args.out)


if __name__ == "__main__":
    main()