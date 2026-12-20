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
- **❓ Integrierte Hilfe-Seite (`/help`):** Erklärt alle Begriffe (kW, MW, kWh, MWh), Knöpfe und Datenquellen ohne Vorwissen.

---

## 💻 Installation & Start (Schritt für Schritt)

Lade dir zuerst unter **Releases** (rechts auf GitHub) das Komplettpaket **`RegioStrom-v0.1.0.zip`** herunter – darin sind Programm **und** alle aufbereiteten Daten (~19 MB) bereits enthalten.

### 🪟 Option A: Windows (für Einsteiger)
1. **ZIP entpacken:** Rechtsklick auf `RegioStrom-v0.1.0.zip` → *Alle extrahieren...* (z. B. auf den Desktop).
2. **Python prüfen:** Falls noch kein Python installiert ist, lade [Python 3.12+](https://www.python.org/downloads/) herunter und setze bei der Installation ganz unten unbedingt den Haken bei **„Add python.exe to PATH“**.
3. **Einmalig Pakete installieren:** Öffne den entpackten Ordner `RegioStrom-v0.1.0`, klicke oben in die Adresszeile des Windows-Explorers, tippe `cmd` ein und drücke **Enter**. Tippe im schwarzen Fenster ein:
   ```bat
   pip install -r requirements.txt
   ```
4. **Starten:** Schließe das Fenster und mache einfach einen **Doppelklick auf `start_regiostrom.bat`**. Dein Browser öffnet sich automatisch unter `http://127.0.0.1:8000`.

### 🍓 Option B: Raspberry Pi (ab Pi 3/4/5, 64-Bit OS)

Kopiere `RegioStrom-v0.1.0.zip` auf deinen Raspberry Pi und entpacke sie im Terminal mit `unzip RegioStrom-v0.1.0.zip`.

#### Weg 1: Mit Docker (empfohlen – startet nach Stromausfall automatisch neu)
```bash
cd RegioStrom-v0.1.0
docker compose up -d --build
```

#### Weg 2: Direkt mit Python (ohne Docker)
```bash
cd RegioStrom-v0.1.0
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

**Im Heimnetzwerk öffnen:** Finde auf dem Pi mit `hostname -I` die IP-Adresse heraus und öffne auf jedem PC, Tablet oder Handy im WLAN `http://<IP-DEINES-PI>:8000`.

---

## 🛡️ Datenvertrauen (3-Stufen-Prinzip)

RegioStrom trennt strikt und optisch sichtbar zwischen drei Vertrauensstufen:
1. **Registerdaten (Blau):** Offizielle Bestands-, Zeitraffer- und Planungsdaten aus dem Marktstammdatenregister (MaStR) kombiniert mit Einwohnerzahlen aus dem Zensus 2022.
2. **Modellschätzung (Gelb):** Transparente Jahres-Energiebilanz auf Basis bundesweiter Volllaststunden (keine stündliche Versorgungssicherheit).
3. **Szenario (Lila):** Interaktive Was-wäre-wenn-Rechnungen für zukünftige Ausbaustufen.

---

## 📚 Datenquellen & Lizenzen

- **Anlagendaten:** Bundesnetzagentur – Marktstammdatenregister (MaStR), Lizenz: `dl-de/by-2-0` (auf PLZ aggregiert)
- **Einwohnerzahlen:** Statistische Ämter des Bundes und der Länder – Zensus 2022 (100m-Gitter), Lizenz: `dl-de/by-2-0` (auf PLZ aggregiert)
- **PLZ-Umrisse:** OpenStreetMap-Mitwirkende, Lizenz: `ODbL`
- **Projekt-Lizenz:** MIT-Lizenz (siehe `LICENSE`)
- **Anlagendaten:** Bundesnetzagentur – Marktstammdatenregister (MaStR), Datenlizenz Deutschland – Namensnennung – Version 2.0 ([dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)), verändert/auf PLZ aggregiert.
- **Einwohnerzahlen:** Statistische Ämter des Bundes und der Länder – Zensus 2022 (100m-Gitter), Datenlizenz Deutschland – Namensnennung – Version 2.0 ([dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)), verändert/auf PLZ aggregiert.
- **PLZ-Umrisse:** © OpenStreetMap-Mitwirkende, Lizenz: [ODbL](https://www.openstreetmap.org/copyright).
- **Projekt-Lizenz:** MIT-Lizenz (siehe `LICENSE`).
