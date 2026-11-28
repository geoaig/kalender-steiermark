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
- Kurze Titel ohne Zusatz „Steiermark“ und ohne Jahreszahl (z. B. „Sommerferien“)
- Nicht enthalten: Landesfeiertage anderer Bundesländer (St. Florian, St. Rupert,
  Tag der Volksabstimmung, St. Martin, St. Leopold)

Quelle: [feiertage-oesterreich.at](https://www.feiertage-oesterreich.at/)

## In Outlook Classic abonnieren

1. **Datei** > **Kontoeinstellungen** > **Kontoeinstellungen…**
2. Registerkarte **Internetkalender** > **Neu…**
3. Die Abo-URL oben einfügen > **Hinzufügen**
4. Ordnername z. B. „Feiertage + Schulferien Steiermark“ > **OK**

Outlook holt Änderungen selbst ab. Standardmäßig hält es sich dabei an die
Empfehlung im Kalender (höchstens alle 12 Stunden). Für sofortige Aktualisierung bei
jedem Senden/Empfangen: in den Internetkalender-Einstellungen **Ändern…** und das
Häkchen bei **Aktualisierungslimit** entfernen.

## Feiertage und Ferien farbig unterscheiden

Jeder Termin trägt eine Kategorie: `Feiertag` oder `Schulferien`.
Outlook Classic übernimmt die Kategorien in der Regel automatisch in seine
Kategorienliste und färbt die Termine ein; die Farben lassen sich unter
**Start** > **Kategorisieren** > **Alle Kategorien…** ändern.

Falls die Termine trotzdem nicht farbig erscheinen, hilft eine bedingte Formatierung:

1. Im abonnierten Kalender: **Ansicht** > **Ansichtseinstellungen** > **Bedingte Formatierung**
2. **Hinzufügen**, Name z. B. „Feiertage“, Farbe wählen
3. **Bedingung…** > Registerkarte **Weitere Auswahlmöglichkeiten** > **Kategorien…**
4. Falls `Feiertag` nicht in der Liste steht: **Neu…** > `Feiertag` anlegen
   (genau so geschrieben) > anhaken > **OK** > **OK**
5. Für die Ferien eine zweite Regel mit der Kategorie `Schulferien` und einer anderen Farbe anlegen

Die Regeln gelten pro Outlook-Profil und müssen auf einem anderen PC neu angelegt werden.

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
