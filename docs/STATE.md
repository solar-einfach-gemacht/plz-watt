# Projektstand (STATE)

**Aktuelle Stufe:** M0 abgeschlossen – bereit für M1
**Letztes Update:** 2026-12-19

## Fertig
- [x] GitHub-Repository (`regiostrom`, privat, MIT-Lizenz) eingerichtet und lokal in VS Code geklont (Windows, Git 2.56.1, Python 3.12.4)
- [x] Pflichtdateien angelegt (`PROJECT_BRIEF.md`, `STATE.md`, `DECISIONS.md`, `DATA_SOURCES.md`, `CONTRACTS.md`, `README.md`)
- [x] Alle Datenquellen und Lizenzen geprüft und in `DATA_SOURCES.md` dokumentiert (MaStR, SMARD, Energy-Charts, Open-Meteo, DWD/Bright Sky, OSM-PLZ, Zensus 2022, Protomaps/PMTiles)
- [x] MaStR-Export-Beschreibung (1,37 MB ZIP) lokal heruntergeladen

## Offen (nächste Stufe: M1)
- [ ] Exakte XML-Feldnamen aus der heruntergeladenen MaStR-Export-Beschreibung prüfen
- [ ] Pipeline bauen: MaStR-Gesamtexport einlesen, bereinigen, pro PLZ/Energieträger/Monat aggregieren
- [ ] Ausgabeformat fest in `docs/CONTRACTS.md` eintragen
- [ ] Plausibilitätscheck gegen offizielle Deutschland-Summen und Tests schreiben

## Bekannte Probleme / Risiken
- MaStR-Gesamtexport ist ca. 3,3 GB groß (ZIP) -> Pipeline muss speicherschonend arbeiten (Streaming / DuckDB / Polars).
- Exakte XML-Feldnamen (Ausrichtung, Neigung, Nabenhöhe, Status, Stilllegung) müssen zu Beginn von M1 anhand der Export-Beschreibung verifiziert werden.

## Nächster Schritt
Neuen Chat für **Stufe M1 (Pipeline MaStR zu PLZ-Aggregaten)** starten und die MaStR-Export-Beschreibung (ZIP-Inhalt) als Grundlage nutzen.