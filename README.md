# ⚡ RegioStrom – Das offene regionale Energie-Dashboard

**Wie viel Strom produziert eigentlich meine Region?**
RegioStrom ist ein kostenloses, lokal installierbares und **100 % offline-fähiges** Open-Source-Dashboard für alle 8.173 Postleitzahlen in Deutschland. Ohne Cloud-Zwang, ohne API-Keys und perfekt geeignet für Windows, Linux, Docker und Raspberry Pi.

---

## ✨ Funktionen (v0.1.0)

- **🗺️ Interaktive Deutschlandkarte:** Alle 8.173 PLZ-Gebiete mit Umschaltung zwischen *EE pro Einwohner*, *Solar (+Balkon-PV)*, *Wind*, *Batteriespeicher (kWh)* und *geplanten Projekten*.
- **⏱️ Zeitraffer (2000 bis heute):** Verfolge im Player, wie sich die Energiewende über die Jahre in Deutschland und deiner Region entwickelt hat.
- **📍 Regionaler Energie-Fingerabdruck:** Installierte Leistung (MW) & Speicherkapazität (MWh), Leistung pro Einwohner und pro km², Vergleich zum Deutschland-Durchschnitt sowie der Zubau der letzten 12 Monate.
- **⚖️ Regionen-Vergleich & 🏆 Top-20-Ranglisten:** Vergleiche zwei PLZ-Gebiete direkt nebeneinander oder entdecke die Spitzenreiter Deutschlands.
- **📊 Modellierte Jahres-Energiebilanz:** Übersetzt abstrakte MW-Zahlen in verständliche Haushalts-Vergleiche (inkl. transparentem Hinweis auf Modellannahmen).
- **🎛️ „Was wäre, wenn …?“-Szenario-Simulator:** Spiele mit Ausbaustufen für PV, Wind, Speicher und Mehrverbrauch (E-Autos & Wärmepumpen).

---

## 🛡️ Datenvertrauen (3-Stufen-Prinzip)

RegioStrom trennt strikt und optisch sichtbar zwischen drei Vertrauensstufen:
1. **Registerdaten (Blau):** Offizielle Bestands-, Zeitraffer- und Planungsdaten aus dem Marktstammdatenregister (MaStR) kombiniert mit Einwohnerzahlen aus dem Zensus 2022.
2. **Modellschätzung (Gelb):** Transparente Jahres-Energiebilanz auf Basis bundesweiter Volllaststunden (keine stündliche Versorgungssicherheit).
3. **Szenario (Lila):** Interaktive Was-wäre-wenn-Rechnungen für zukünftige Ausbaustufen.

---

## 🚀 Schnellstart

### Voraussetzungen
- Python 3.12+ **oder** Docker
- Aufbereitete Daten im Ordner `data/processed/` (`plz_summary.parquet`, `plz_timeseries.parquet`, `plz_meta.parquet`, `plz_boundaries.geojson` – insgesamt nur ~19 MB)

### Option A: Windows (Doppelklick)
1. Abhängigkeiten einmalig installieren:
   ```bash
   pip install -r requirements.txt