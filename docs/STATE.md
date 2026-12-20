# Projektstand (STATE)

**Aktuelle Stufe:** M5 abgeschlossen – bereit für M6
**Letztes Update:** 2026-12-20

## Fertig
- [x] M0: Repo-Setup, Pflichtdateien, Datenquellen & Lizenzen geprüft
- [x] M1: MaStR-Turbo-Pipeline (`pipeline/mastr_pipeline.py`) + Tests + Echtdatenlauf (~9,5 MB Parquet)
- [x] M2: Geo- & Zensus-Pipeline (`pipeline/geo_pipeline.py`) + Tests + Echtdatenlauf (8.173 PLZ, 82,57 Mio. Einw.)
- [x] M3: FastAPI-Backend (`backend/app.py`), erste interaktive Deutschlandkarte (`frontend/index.html`) & API-Tests
- [x] M4: Zeitraffer-Player (2000–heute), Ausbau-Diagramm, PLZ-Vergleich, Top-20-Ranglisten & Zukunfts-Datumsfix
- [x] M5: Transparentes Jahres-Energiebilanz-Modell (`GET /api/plz/{plz}/model`, `data_trust: "modelliert"`) mit Haushalts-Vergleichen & Disclaimer
- [x] M5: Optisch getrennte Modellschätzung im Frontend integriert
- [x] M5: 100 % Offline-Betrieb durch lokales Leaflet in `frontend/vendor/`
- [x] M5: Start- & Deployment-Paket angelegt (`requirements.txt`, `Dockerfile`, `docker-compose.yml`, `start_regiostrom.bat`)
- [x] M5: Tests in `tests/test_api.py` erweitert (`3 passed`) & `docs/CONTRACTS.md` aktualisiert

## Offen (nächste Stufe: M6 – „Was wäre, wenn …?“-Szenario-Regler & Release v0.1)
- [ ] Interaktiver Szenario-Tab (`data_trust: "szenario"`) für die eigene PLZ: Regler für PV-Ausbau, Wind-Ausbau, Batteriespeicher & Mehrverbrauch (E-Autos / Wärmepumpen)
- [ ] Aussagekräftige `README.md` für GitHub-Besucher & YouTube-Zuschauer (Screenshots, Schnellstart für Windows & Docker/Raspberry Pi, Datenquellen & Lizenz)
- [ ] Abschlussprüfung aller Tests (`pytest`) und Release-Tag `v0.1.0`

## Bekannte Probleme / Risiken
- Keine offenen Blocker. Das Dashboard läuft komplett lokal und ohne Internetverbindung.

## Nächster Schritt
Start von **Stufe M6 („Was wäre, wenn …?“-Szenario-Simulator & GitHub-Release v0.1.0)** – entweder direkt hier im Chat oder mit dem M6-Start-Prompt.