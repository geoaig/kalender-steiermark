# Feiertage + Schulferien Steiermark

Automatisch aktualisierter Internetkalender (.ics) mit den gesetzlichen Feiertagen
Österreichs und den Schulferien der Steiermark, z. B. für Outlook.

## Abo-URL

```
https://geoaig.github.io/kalender-steiermark/ferien.ics
```

## Inhalt

- Bundesweite Feiertage (ohne „(§)“ im Titel) sowie Heiliger Abend, Karfreitag und Silvester
- St. Josef (19. März, Landesfeiertag Steiermark) als ein wiederkehrender Termin
- Schulferien Steiermark (Semester-, Oster-, Pfingst-, Sommer-, Herbst-, Weihnachtsferien, Allerseelen)
- Nicht enthalten: Landesfeiertage anderer Bundesländer (St. Florian, St. Rupert,
  Tag der Volksabstimmung, St. Martin, St. Leopold)

Quelle: [feiertage-oesterreich.at](https://www.feiertage-oesterreich.at/)

## In Outlook Classic abonnieren

1. **Datei** > **Kontoeinstellungen** > **Kontoeinstellungen…**
2. Registerkarte **Internetkalender** > **Neu…**
3. Die Abo-URL oben einfügen > **Hinzufügen**
4. Ordnername z. B. „Feiertage + Schulferien Steiermark“ > **OK**

Outlook holt Änderungen selbst ab (je nach Einstellung alle paar Stunden bis einmal täglich).

## Funktionsweise

- `build_calendar.py` (nur Python-Standardbibliothek) lädt beide Quellen, filtert,
  bereinigt, sortiert und schreibt `docs/ferien.ics`.
- Ist eine Quelle nicht erreichbar, leer oder ungültig, bricht das Skript ab –
  die zuletzt veröffentlichte Datei bleibt erhalten.
- Die Datei wird nur geschrieben, wenn sich der Inhalt (ohne `DTSTAMP`) geändert hat.
- GitHub Actions (`.github/workflows/update-calendar.yml`) läuft täglich und kann
  manuell gestartet werden. Committet wird nur bei Änderungen. Ein Keepalive-Schritt
  erzeugt nach 45 Tagen ohne Commit einen leeren Commit, damit GitHub den geplanten
  Workflow nicht nach 60 Tagen Inaktivität abschaltet.
- GitHub Pages veröffentlicht den Ordner `docs/` vom Branch `main`.

Lokal ausführen:

```
python build_calendar.py               # schreibt docs/ferien.ics
python build_calendar.py --validate docs/ferien.ics
```
