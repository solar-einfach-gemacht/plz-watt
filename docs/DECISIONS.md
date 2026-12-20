# Entscheidungslog (DECISIONS)

Hier stehen alle festen Architekturentscheidungen mit Datum und Begründung, damit das Projekt über viele Sitzungen konsistent bleibt.

| Datum | Entscheidung | Begründung | Status |
|---|---|---|---|
| 2026-12-19 | Projekt-Lizenz: MIT-Lizenz | Einfach, offen und weit verbreitet für Open-Source-Projekte | Beschlossen |
| 2026-12-19 | Datenvertrauen immer in 3 Stufen kennzeichnen (`registerdaten`, `modelliert`, `szenario`) | Projekt bleibt wissenschaftlich seriös und transparent | Beschlossen |
| 2026-12-19 | Nur PLZ-Aggregation, keine Einzelgebäude auf der Karte | Datenschutz und bessere Performance im Browser | Beschlossen |
| 2026-12-19 | Wetterdaten primär über DWD Open Data / Bright Sky statt Open-Meteo | Open-Meteo Free API ist strikt nicht-kommerziell und hat Limits bei vielen Installationen; DWD/Bright Sky ist für DE offener und hochaufgelöst | Beschlossen |
| 2026-12-19 | Einwohner pro PLZ über Zensus-2022-Gitterdaten (`dl-de/by-2-0`) | Offene Lizenz geprüft; räumliche Verschneidung vermeidet Doppelzählungen bei gemeindeübergreifenden PLZ | Beschlossen |
| 2026-12-19 | Kartenkacheln über Protomaps / PMTiles (OSM-Basis) | Kein API-Key-Zwang, keine fremden Rate-Limits bei vielen Nutzern | Beschlossen |
| 2026-12-19 | MaStR-Pipeline mit `lxml.iterparse` -> temporäre CSV -> `DuckDB` -> ZSTD-Parquet | Verarbeitet 3,3 GB ZIP in wenigen Minuten mit geringem RAM; Ergebnis nur ~9,5 MB | Beschlossen |
| 2026-12-19 | Speicherkapazität (kWh) über `AnlagenStromSpeicher*.xml` (`VerknuepfteEinheitenMaStRNummern`) verknüpfen | Im realen MaStR-Export zuverlässig gepflegt; bei Mehrfachverknüpfung gleichmäßig aufteilen | Beschlossen |
| 2026-12-19 | Offline-first mit optionalem Auto-Update über GitHub-Releases | Nutzer brauchen keine eigene WLAN-Eingabe im Programm; ohne Internet laufen gespeicherte Daten, mit Internet werden nur ~10 MB Parquet-Updates geladen | Beschlossen |
| 2026-12-19 | Zensus-2022-100m-Gitter in `EPSG:3035` räumlich auf OSM-PLZ-Polygone mappen; Geometrien mit `tolerance=0.001` vereinfachen | Exakte Flächen- und Einwohnerzuordnung (82,57 Mio., 99,93 % MaStR-Abdeckung) bei kompakten 9,46 MB GeoJSON | Beschlossen |
| 2026-12-20 | M3-MVP mit FastAPI + DuckDB (ohne separate Datenbank-Installation) und leichtgewichtigem HTML/Leaflet-Frontend | Minimaler Wartungsaufwand, blitzschneller Start auf Windows & Raspberry Pi, sofort lauffähiges MVP | Beschlossen |
| 2026-12-20 | Zeitraffer und 12-Monats-Zubau im Backend auf aktuelles Jahr/Monat deckeln | Im echten MaStR-Export existieren Tippfehler-Daten weit in der Zukunft (z. B. Jahr 9999), die den Slider sonst verzerren | Beschlossen |
| 2026-12-20 | Pro-Kopf-Ranglisten (`ee_per_capita`) erst ab 100 Einwohnern werten | Verhindert verzerrte Platzierungen durch unbewohnte Gewerbe-/Windpark-PLZ mit einzelnen Einwohnern | Beschlossen |
| 2026-12-20 | Jahres-Energiebilanz (`modelliert`) mit transparenten DE-Volllaststunden (Solar 950 h, Balkon 850 h, Wind 2200 h, Biomasse 5500 h, Wasser 4000 h) und 1.600 kWh/Einw. Haushaltsstrom | Nachvollziehbar, wissenschaftlich redlich mit Pflicht-Disclaimer und klarer optischer Trennung von den Registerdaten | Beschlossen |
| 2026-12-20 | Leaflet lokal in `frontend/vendor/` ablegen + `Dockerfile` / `docker-compose.yml` / `start_regiostrom.bat` bereitstellen | Garantiert 100 % Offline-Betrieb und einfachen Start für Windows-, Docker- und Raspberry-Pi-Nutzer | Beschlossen |