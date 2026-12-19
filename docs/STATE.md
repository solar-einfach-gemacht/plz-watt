# Projektstand (STATE)

**Aktuelle Stufe:** M1 abgeschlossen – bereit für M2
**Letztes Update:** 2026-12-19

## Fertig
- [x] M0: Repo-Setup, Pflichtdateien, Datenquellen & Lizenzen geprüft
- [x] M1: Exakte MaStR-XML-Feldnamen aus offizieller Dokumentation (Rev. 26.2.1) verifiziert
- [x] M1: Speicherschonende Turbo-Pipeline (`pipeline/mastr_pipeline.py`) mit `lxml` + CSV-Zwischenstufe + `DuckDB` gebaut
- [x] M1: Automatischer Test (`tests/test_mastr_pipeline.py`) läuft grün (`pytest`)
- [x] M1: Echtdaten-Lauf mit komplettem MaStR-Gesamtexport (3,3 GB ZIP) erfolgreich -> 2 kompakte Parquet-Dateien (~9,5 MB gesamt)
- [x] M1: Plausibilitätscheck Deutschland (`in_betrieb`): Solar 134,16 GW, Balkon-PV 1,74 GW, Wind 72,92 GW, Speicher 30,16 GW / 161,23 GWh, Biomasse 9,00 GW, Wasser 4,54 GW
- [x] M1: Finales Datenformat in `docs/CONTRACTS.md` festgeschrieben

## Offen (nächste Stufe: M2 – Geodaten und Strukturdaten)
- [ ] PLZ-Polygone (OpenStreetMap-Basis) beschaffen und geometrisch vereinfachen
- [ ] Einwohnerzahlen pro PLZ über Zensus-2022-Gitterdaten räumlich zuordnen
- [ ] Landkreis, Bundesland und PLZ-Mittelpunkt (für spätere Wetterabfragen) berechnen
- [ ] Abgleich: Haben alle PLZ aus `plz_summary.parquet` eine Geometrie? Ausnahmen dokumentieren

## Bekannte Probleme / Risiken
- Keine offenen Bugs in M1.
- Hinweis für M2: PLZ-Grenzen decken sich nicht mit Gemeindegrenzen -> räumliche Verschneidung mit Zensus-2022-Gitterdaten nutzen.

## Nächster Schritt
Start von **Stufe M2 (Geodaten und Strukturdaten)** – entweder direkt hier im Chat oder mit dem neuen M2-Start-Prompt.