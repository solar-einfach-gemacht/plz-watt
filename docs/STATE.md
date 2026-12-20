# Projektstand (STATE)

**Aktuelle Stufe:** M3 abgeschlossen – bereit für M4
**Letztes Update:** 2026-12-20

## Fertig
- [x] M0: Repo-Setup, Pflichtdateien, Datenquellen & Lizenzen geprüft
- [x] M1: MaStR-Turbo-Pipeline (`pipeline/mastr_pipeline.py`) + Tests (`pytest`) + Echtdatenlauf (~9,5 MB Parquet)
- [x] M2: Geo- & Zensus-Pipeline (`pipeline/geo_pipeline.py`) + Tests + Echtdatenlauf (8.173 PLZ, 82,57 Mio. Einw., 99,93 % MaStR-Abdeckung)
- [x] M3: FastAPI-Backend (`backend/app.py`) mit DuckDB-Direktabfragen auf Parquet/GeoJSON gebaut
- [x] M3: API-Endpunkte für Meta, Suche, PLZ-Detail (inkl. Energie-Fingerabdruck, 12-Monats-Zubau, geplante Projekte), Zeitreihe und Karten-Übersicht implementiert
- [x] M3: Interaktives Web-Frontend (`frontend/index.html`) mit Leaflet-Deutschlandkarte, Live-Suche, 5 Kartenebenen und Detail-Seitenleiste erfolgreich im Browser getestet
- [x] M3: Automatische API-Tests (`tests/test_api.py`) laufen grün (`3 passed`)
- [x] M3: Finaler API-Vertrag in `docs/CONTRACTS.md` festgeschrieben

## Offen (nächste Stufe: M4 – Zeitraffer 2000–heute, PLZ-Vergleich & Ranglisten)
- [ ] Interaktiver Zeitraffer-Slider (2000 bis heute) mit synchroner Kartenfärbung und Ausbau-Diagramm
- [ ] Direktvergleich zweier PLZ-Gebiete (Side-by-Side Energie-Fingerabdruck)
- [ ] PLZ-Ranglisten / Energie-Wettbewerb (Top-PLZ nach EE/Einwohner, Solar, Wind, Speicher)
- [ ] Optional: Verständliche Modellvergleiche („entspricht rechnerisch X Haushalten“, klar als `modelliert` gekennzeichnet)

## Bekannte Probleme / Risiken
- Hinweis: Im globalen Python gab es eine Versionswarnung wegen `platformio` (`starlette`). Bei Bedarf später eigene `.venv` für RegioStrom anlegen.
- Das Frontend lädt aktuell Leaflet (CSS/JS) noch von einem CDN (`unpkg.com`). Für 100 % Offline-Betrieb später lokal in `frontend/vendor/` ablegen.

## Nächster Schritt
Start von **Stufe M4 (Zeitraffer, PLZ-Vergleich & Ranglisten)** – entweder direkt hier im Chat oder mit dem M4-Start-Prompt.