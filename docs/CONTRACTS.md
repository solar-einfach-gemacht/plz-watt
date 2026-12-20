# Datenverträge (CONTRACTS)

Hier stehen die exakten Dateiformate, Spaltennamen und JSON-Strukturen zwischen Pipeline, Backend und Frontend. Keine Stufe darf diese Formate ohne Update dieser Datei ändern.

## 1. Pipeline -> Backend: MaStR-Daten (finalisiert in M1)

- **Format:** Apache Parquet (ZSTD-komprimiert), erzeugt durch `pipeline/mastr_pipeline.py`
- **Datenvertrauensstufe:** `registerdaten` (Quelle: MaStR-Gesamtdatenexport)
- **Zielordner:** `data/processed/`

### Datei 1: `plz_summary.parquet` (~0,5 MB)
Aktueller Bestand pro Postleitzahl, Energieträger und Betriebsstatus.

| Spalte | Typ | Beschreibung / Beispiel |
|---|---|---|
| `plz` | `VARCHAR` | 5-stellige deutsche Postleitzahl (z. B. `"26345"`) |
| `energy_type` | `VARCHAR` | `"solar"`, `"balkon_pv"`, `"wind"`, `"speicher"`, `"biomasse"`, `"wasser"` |
| `status` | `VARCHAR` | `"in_betrieb"`, `"in_planung"`, `"stillgelegt"`, `"voruebergehend_stillgelegt"`, `"sonstige"`, `"unbekannt"` |
| `capacity_kw` | `DOUBLE` | Installierte Leistung in kW (Bruttoleistung, Fallback Nettonennleistung), auf 3 Nachkommastellen gerundet |
| `storage_kwh` | `DOUBLE` | Nutzbare Speicherkapazität in kWh (nur bei `energy_type = 'speicher'`, sonst `0.0`) |
| `unit_count` | `BIGINT` | Anzahl der Anlagen |

### Datei 2: `plz_timeseries.parquet` (~9,0 MB)
Monatliche Veränderungen (Zugänge und Stilllegungen) für den Zeitraffer ab 2000. Alle Inbetriebnahmen vor 2000-01 werden als Startbestand im Monat `"1999-12"` gebündelt.

| Spalte | Typ | Beschreibung / Beispiel |
|---|---|---|
| `plz` | `VARCHAR` | 5-stellige deutsche Postleitzahl |
| `month` | `VARCHAR` | Monat im Format `YYYY-MM` (z. B. `"1999-12"`, `"2024-03"`) |
| `energy_type` | `VARCHAR` | `"solar"`, `"balkon_pv"`, `"wind"`, `"speicher"`, `"biomasse"`, `"wasser"` |
| `delta_kw` | `DOUBLE` | Netto-Leistungsänderung in kW in diesem Monat (negativ bei Stilllegung) |
| `delta_kwh` | `DOUBLE` | Netto-Speicherkapazitätsänderung in kWh in diesem Monat |
| `delta_count` | `BIGINT` | Netto-Änderung der Anlagenanzahl in diesem Monat |

## 2. Geodaten & Strukturdaten (finalisiert in M2)

- **Erzeugt durch:** `pipeline/geo_pipeline.py`
- **Quellen:** OpenStreetMap PLZ-Polygone (ODbL) + Destatis Zensus 2022 100m-Bevölkerungsgitter (`dl-de/by-2-0`)
- **Zielordner:** `data/processed/`

### Datei 3: `plz_meta.parquet` (~200 KB)
Struktur- und Standortdaten pro Postleitzahl (8.173 PLZ-Gebiete, 82,57 Mio. Einwohner).

| Spalte | Typ | Beschreibung / Beispiel |
|---|---|---|
| `plz` | `VARCHAR` | 5-stellige deutsche Postleitzahl (z. B. `"26345"`) |
| `name` | `VARCHAR` | Bereinigter Ortsname ohne vorangestellte PLZ (z. B. `"Bockhorn"`) |
| `population` | `BIGINT` | Einwohnerzahl laut Zensus 2022 (räumliche Zuordnung des 100m-Gitters) |
| `area_km2` | `DOUBLE` | Fläche der PLZ in km² (berechnet in EPSG:3035, auf 3 Nachkommastellen gerundet) |
| `center_lat` | `DOUBLE` | Breitengrad des PLZ-Mittelpunkts in WGS84 (EPSG:4326) für Wetter-APIs |
| `center_lon` | `DOUBLE` | Längengrad des PLZ-Mittelpunkts in WGS84 (EPSG:4326) für Wetter-APIs |

### Datei 4: `plz_boundaries.geojson` (~9,5 MB)
Vereinfachte PLZ-Umrisse (WGS84 / EPSG:4326, `simplify_tolerance=0.001`, Topologie erhalten) für die schnelle Darstellung im Browser.
- **Properties pro Feature:** `plz` (String), `name` (String)

## 3. Backend -> Frontend API (finalisiert in M3)

- **Server:** FastAPI + DuckDB (`backend/app.py`), ausgeliefert unter `http://127.0.0.1:8000`
- **Datenvertrauensstufe:** Alle M3-Endpunkte liefern `"data_trust": "registerdaten"`

| Endpunkt | Methode | Antwort / Zweck |
|---|---|---|
| `/` | `GET` | Liefert `frontend/index.html` aus |
| `/api/meta` | `GET` | Projektversion, Datenstand (`data_updated`), Quellen/Lizenzen und `benchmarks_de` (DE-Durchschnitt kW/Einwohner & kW/km²) |
| `/api/search?q=...` | `GET` | Bis zu 12 Treffer nach PLZ oder Ortsname (`plz`, `name`, `population`) |
| `/api/plz/{plz}` | `GET` | Detaildaten: `meta`, `in_betrieb`, `in_planung`, `recent_12m` (Zubau letzte 12 Monate), `fingerprint` (kW/Einw., kW/km², DE-Vergleich) |
| `/api/plz/{plz}/timeline` | `GET` | Monatliche Veränderungs-Events (`month`, `energy_type`, `delta_kw`, `delta_kwh`, `delta_count`) ab `1999-12` |
| `/api/map/summary` | `GET` | Map-Dictionary `{plz: {ee_kw, solar_kw, wind_kw, storage_kwh, planned_kw, ee_per_capita}}` für schnelle Kartenfärbung |
| `/api/map/boundaries` | `GET` | Liefert `plz_boundaries.geojson` (`application/geo+json`) |