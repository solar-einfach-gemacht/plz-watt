"""Tests für die MaStR-Pipeline mit künstlichen Mini-XML-Daten im echten MaStR-Format."""

import zipfile
from pathlib import Path

import duckdb

from pipeline.mastr_pipeline import run_pipeline


def _create_sample_mastr_zip(zip_path: Path) -> None:
    """Erzeugt ein winziges MaStR-ZIP (UTF-16) mit allen wichtigen Testfällen."""
    katalog_xml = """<?xml version="1.0" encoding="utf-16"?>
    <Katalogwerte>
        <Katalogwert><Id>35</Id><Wert>In Betrieb</Wert></Katalogwert>
        <Katalogwert><Id>31</Id><Wert>In Planung</Wert></Katalogwert>
        <Katalogwert><Id>38</Id><Wert>Endgültig stillgelegt</Wert></Katalogwert>
        <Katalogwert><Id>853</Id><Wert>Hausdach, Gebäude und Fassade</Wert></Katalogwert>
        <Katalogwert><Id>2961</Id><Wert>Steckerfertige Solaranlage (sog. Balkonkraftwerk)</Wert></Katalogwert>
    </Katalogwerte>"""

    solar_xml = """<?xml version="1.0" encoding="utf-16"?>
    <EinheitenSolar>
        <!-- Normale PV in Betrieb -->
        <EinheitSolar>
            <EinheitMastrNummer>SEE001</EinheitMastrNummer>
            <Postleitzahl>26345</Postleitzahl>
            <Inbetriebnahmedatum>2022-05-15</Inbetriebnahmedatum>
            <EinheitBetriebsstatus>35</EinheitBetriebsstatus>
            <Bruttoleistung>10.5</Bruttoleistung>
            <ArtDerSolaranlage>853</ArtDerSolaranlage>
        </EinheitSolar>
        <!-- Duplikat von SEE001 (muss ignoriert werden) -->
        <EinheitSolar>
            <EinheitMastrNummer>SEE001</EinheitMastrNummer>
            <Postleitzahl>26345</Postleitzahl>
            <Inbetriebnahmedatum>2022-05-15</Inbetriebnahmedatum>
            <EinheitBetriebsstatus>35</EinheitBetriebsstatus>
            <Bruttoleistung>10.5</Bruttoleistung>
            <ArtDerSolaranlage>853</ArtDerSolaranlage>
        </EinheitSolar>
        <!-- Balkonkraftwerk -->
        <EinheitSolar>
            <EinheitMastrNummer>SEE002</EinheitMastrNummer>
            <Postleitzahl>26345</Postleitzahl>
            <Inbetriebnahmedatum>2024-03-10</Inbetriebnahmedatum>
            <EinheitBetriebsstatus>35</EinheitBetriebsstatus>
            <Bruttoleistung>0.8</Bruttoleistung>
            <ArtDerSolaranlage>2961</ArtDerSolaranlage>
        </EinheitSolar>
        <!-- Ungültige PLZ (muss gefiltert werden) -->
        <EinheitSolar>
            <EinheitMastrNummer>SEE003</EinheitMastrNummer>
            <Postleitzahl>ABC</Postleitzahl>
            <Inbetriebnahmedatum>2023-01-01</Inbetriebnahmedatum>
            <EinheitBetriebsstatus>35</EinheitBetriebsstatus>
            <Bruttoleistung>5.0</Bruttoleistung>
            <ArtDerSolaranlage>853</ArtDerSolaranlage>
        </EinheitSolar>
    </EinheitenSolar>"""

    wind_xml = """<?xml version="1.0" encoding="utf-16"?>
    <EinheitenWind>
        <!-- Stillgelegte Windanlage -->
        <EinheitWind>
            <EinheitMastrNummer>SEE004</EinheitMastrNummer>
            <Postleitzahl>26345</Postleitzahl>
            <Inbetriebnahmedatum>2005-06-01</Inbetriebnahmedatum>
            <DatumEndgueltigeStilllegung>2023-11-20</DatumEndgueltigeStilllegung>
            <EinheitBetriebsstatus>38</EinheitBetriebsstatus>
            <Bruttoleistung>2000.0</Bruttoleistung>
        </EinheitWind>
    </EinheitenWind>"""

    speicher_einheit_xml = """<?xml version="1.0" encoding="utf-16"?>
    <EinheitenStromSpeicher>
        <EinheitStromSpeicher>
            <EinheitMastrNummer>SEE005</EinheitMastrNummer>
            <Postleitzahl>26345</Postleitzahl>
            <Inbetriebnahmedatum>2024-01-12</Inbetriebnahmedatum>
            <EinheitBetriebsstatus>35</EinheitBetriebsstatus>
            <Bruttoleistung>5.0</Bruttoleistung>
            <SpeMaStRNummer>SPE001</SpeMaStRNummer>
        </EinheitStromSpeicher>
    </EinheitenStromSpeicher>"""

    speicher_anlage_xml = """<?xml version="1.0" encoding="utf-16"?>
    <AnlagenStromSpeicher>
        <AnlageStromSpeicher>
            <MaStRNummer>SPE001</MaStRNummer>
            <NutzbareSpeicherkapazitaet>10.2</NutzbareSpeicherkapazitaet>
        </AnlageStromSpeicher>
    </AnlagenStromSpeicher>"""

    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("Katalogwerte.xml", katalog_xml.encode("utf-16"))
        zf.writestr("EinheitenSolar_1.xml", solar_xml.encode("utf-16"))
        zf.writestr("EinheitenWind_1.xml", wind_xml.encode("utf-16"))
        zf.writestr("EinheitenStromSpeicher_1.xml", speicher_einheit_xml.encode("utf-16"))
        zf.writestr("AnlagenStromSpeicher_1.xml", speicher_anlage_xml.encode("utf-16"))


def test_mastr_pipeline_aggregation_and_cleaning(tmp_path: Path) -> None:
    zip_path = tmp_path / "sample_mastr.zip"
    out_dir = tmp_path / "out"
    _create_sample_mastr_zip(zip_path)

    result = run_pipeline(zip_path, out_dir)

    # 4 gültige Anlagen (Duplikat SEE001 und ungültige PLZ SEE003 wurden entfernt)
    assert result["total_rows"] == 4

    con = duckdb.connect()
    summary = con.execute(
        f"SELECT plz, energy_type, status, capacity_kw, storage_kwh, unit_count "
        f"FROM '{result['summary_path'].as_posix()}'"
    ).fetchall()

    summary_map = {(r[0], r[1], r[2]): (r[3], r[4], r[5]) for r in summary}
    assert summary_map[("26345", "solar", "in_betrieb")] == (10.5, 0.0, 1)
    assert summary_map[("26345", "balkon_pv", "in_betrieb")] == (0.8, 0.0, 1)
    assert summary_map[("26345", "speicher", "in_betrieb")] == (5.0, 10.2, 1)
    assert summary_map[("26345", "wind", "stillgelegt")] == (2000.0, 0.0, 1)

    # Prüfe, dass die Stilllegung der Windanlage als Minus-Wert im Monat 2023-11 auftaucht
    wind_ts = con.execute(
        f"SELECT month, delta_kw, delta_count FROM '{result['timeseries_path'].as_posix()}' "
        f"WHERE energy_type = 'wind' ORDER BY month"
    ).fetchall()
    assert wind_ts == [("2005-06", 2000.0, 1), ("2023-11", -2000.0, -1)]
    con.close()