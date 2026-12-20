# Projektstand (STATE)

**Aktuelle Stufe:** M4 abgeschlossen – bereit für M5
**Letztes Update:** 2026-12-20

## Fertig
- [x] M0: Repo-Setup, Pflichtdateien, Datenquellen & Lizenzen geprüft
- [x] M1: MaStR-Turbo-Pipeline (`pipeline/mastr_pipeline.py`) + Tests + Echtdatenlauf (~9,5 MB Parquet)
- [x] M2: Geo- & Zensus-Pipeline (`pipeline/geo_pipeline.py`) + Tests + Echtdatenlauf (8.173 PLZ, 82,57 Mio. Einw.)
- [x] M3: FastAPI-Backend (`backend/app.py`), erste interaktive Deutschlandkarte (`frontend/index.html`) & API-Tests
- [x] M4: Interaktiver Zeitraffer-Player (2000 bis heute) mit RAM-Cache & Play/Pause-Steuerung
- [x] M4: Ausbau-Verlauf-Diagramm (SVG) pro PLZ für Solar & Wind
- [x] M4: Direktvergleich zweier PLZ-Gebiete (Side-by-Side mit Gewinner-Markierung)
- [x] M4: Energie-Wettbewerb / Top-20-Ranglisten (EE/Einw. ab 100 Einw., Solar, Wind, Speicher)
- [x] M4: Bugfix für fehlerhafte Zukunftsdaten im MaStR (z. B. Jahr 9999) – Zeitraffer & 12-Monats-Zubau auf aktuelles Jahr/Monat gedeckelt
- [x] M4: Tests in `tests/test_api.py` erweitert (`3 passed`) & `docs/CONTRACTS.md` aktualisiert

## Offen (nächste Stufe: M5 – Verständliche Modellvergleiche, Regionale Energiebilanz & Offline/Docker-Paket)
- [ ] Erste regionale Jahres-Erzeugungs- und Verbrauchsschätzung (klar als `modelliert` gekennzeichnet, inkl. Unsicherheitshinweis)
- [ ] Verständliche Haushalts-Vergleiche („entspricht rechnerisch dem Jahresstrombedarf von X Haushalten“)
- [ ] 100 % Offline-Fähigkeit im Frontend (Leaflet lokal statt CDN)
- [ ] Einfacher Start für Nutzer (Docker / Startskript für Windows & Raspberry Pi)

## Bekannte Probleme / Risiken
- Leaflet-CSS/JS wird aktuell noch über `unpkg.com` geladen (für echten Offline-Betrieb in M5 lokal ablegen).

## Nächster Schritt
Start von **Stufe M5 (Modellierte Energiebilanz, Haushalts-Vergleiche & Offline/Docker-Paket)** – entweder direkt hier im Chat oder mit dem M5-Start-Prompt.