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