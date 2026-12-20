# Projektstand (STATE)

**Aktuelle Stufe:** M2 abgeschlossen – bereit für M3
**Letztes Update:** 2026-12-19

## Fertig
- [x] M0: Repo-Setup, Pflichtdateien, Datenquellen & Lizenzen geprüft
- [x] M1: MaStR-Turbo-Pipeline (`pipeline/mastr_pipeline.py`) + Tests (`pytest`) + Echtdatenlauf (~9,5 MB Parquet)
- [x] M2: Geo- & Zensus-Pipeline (`pipeline/geo_pipeline.py`) mit `geopandas` + `DuckDB` gebaut
- [x] M2: Automatischer Test (`tests/test_geo_pipeline.py`) läuft grün (`2 passed`)
- [x] M2: Echtdatenlauf in 8,7 Sekunden: 8.173 PLZ-Gebiete, 82.565.685 Einwohner (Zensus 2022 100m-Gitter), `plz_meta.parquet` (200 KB) & `plz_boundaries.geojson` (9,46 MB)
- [x] M2: Abgleich mit MaStR: 8.160 von 8.166 PLZ haben eine Geometrie (99,93 %); 6 fehlende Sonder-/Postfach-PLZ dokumentiert
- [x] M2: Finales M2-Datenformat in `docs/CONTRACTS.md` festgeschrieben

## Offen (nächste Stufe: M3 – Backend API & erste interaktive Karte)
- [ ] Schlankes Python-Backend (FastAPI + DuckDB) im Ordner `backend/` bauen
- [ ] API-Endpunkte für PLZ-Suche, Detailansicht, Zeitverlauf und Karten-Übersicht bereitstellen
- [ ] Erstes interaktives Web-Frontend (Karte + Suche + Kennzahlen pro PLZ) anbinden
- [ ] API-Tests in `tests/` schreiben und API-Vertrag in `docs/CONTRACTS.md` finalisieren

## Bekannte Probleme / Risiken
- 6 PLZ aus dem MaStR (`64743`, `76555`, `81248`, `88340`, `98694`, `99331`) haben keine Flächengeometrie (Postfach-/Großempfänger- oder historische PLZ). Das Backend muss diese Fälle sauber abfangen (ohne Absturz).

## Nächster Schritt
Start von **Stufe M3 (Backend API & erste interaktive Karte)** – entweder direkt hier im Chat oder mit dem M3-Start-Prompt.