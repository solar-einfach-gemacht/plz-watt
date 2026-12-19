# Datenverträge (CONTRACTS)

Hier stehen die exakten Dateiformate, Spaltennamen und JSON-Strukturen zwischen Pipeline, Backend und Frontend. Keine Stufe darf diese Formate ohne Update dieser Datei ändern.

## 1. Pipeline -> Backend (finalisiert in M1)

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

## 2. Geodaten & Strukturdaten (ab M2)
*Status: Entwurf, wird in M2 finalisiert.*

- `plz_meta.parquet`: `plz`, `name`, `district`, `state`, `population`, `area_km2`, `center_lat`, `center_lon`
- `plz_boundaries`: vereinfachte PLZ-Polygone (GeoJSON / PMTiles)

## 3. Backend -> Frontend API (ab M3)
*Status: Entwurf, wird in M3 finalisiert.*

- `GET /api/plz/{plz}` – Aktueller Bestand (mit Feld `data_trust: "registerdaten"`)
- `GET /api/plz/{plz}/timeline` – Monatlicher Verlauf ab 2000
- `GET /api/search?q=...` – Suche nach PLZ oder Ortsname
- `GET /api/meta` – Datenstand und Quellenangaben