#!/usr/bin/env python3
"""Fuehrt die Kalender "Feiertage Oesterreich" und "Schulferien Steiermark"
zu einer .ics-Datei zusammen (nur Python-Standardbibliothek).

Aufruf:
    python build_calendar.py [AUSGABEDATEI]        # Standard: docs/ferien.ics
    python build_calendar.py --validate DATEI      # nur pruefen

Exit-Codes: 0 = ok (geaendert oder unveraendert), 1 = Fehler (Datei unangetastet).
"""

import os
import re
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone

# (URL, Kategorie) - die Kategorie wird jedem Termin der Quelle als CATEGORIES mitgegeben,
# damit Outlook sie per bedingter Formatierung einfaerben kann.
SOURCES = [
    ("https://www.feiertage-oesterreich.at/kalender-download/ics/feiertage-oesterreich.ics",
     "Feiertag"),
    ("https://www.feiertage-oesterreich.at/kalender-download/ics/schulferien-steiermark.ics",
     "Schulferien"),
]
DEFAULT_OUTPUT = os.path.join("docs", "ferien.ics")
CALNAME = "Feiertage + Schulferien Steiermark"

# Landesfeiertage anderer Bundeslaender (Vergleich auf den bereinigten Titel)
DROP_TITLES = {
    "St. Florian",              # Oberoesterreich
    "St. Rupert",               # Salzburg
    "Tag der Volksabstimmung",  # Kaernten
    "St. Martin",               # Burgenland
    "St. Leopold",              # Wien, Niederoesterreich
}
# Jaehrliche Einzeltermine, die durch den wiederkehrenden St.-Josef-Eintrag abgedeckt sind
DROP_PATTERN = re.compile(r"^St\. Josef Steiermark \d{4}$")
# Ueberfluessiger Titel-Zusatz " Steiermark" bzw. " Steiermark JJJJ"
STRIP_SUFFIX = re.compile(r"\s+Steiermark(\s+\d{4})?$")
JOSEF_DESCRIPTION = (
    "Der 19. März (St. Josef) ist ein Feiertag im Sinne des Landesrechts und somit "
    "nicht generell arbeitsfrei. In der Steiermark wird der Heilige Josef als "
    "Landesschutzpatron gefeiert - Schulen\\, Ämter und Behörden haben geschlossen."
)

MIN_EVENTS_PER_SOURCE = 10
MIN_EVENTS_TOTAL = 50
TIMEOUT = 30
USER_AGENT = "kalender-steiermark/1.0 (+https://github.com)"


class CalendarError(Exception):
    pass


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                raise CalendarError(f"{url}: HTTP {resp.status}")
            raw = resp.read()
    except CalendarError:
        raise
    except Exception as exc:  # URLError, HTTPError, Timeout, ...
        raise CalendarError(f"{url}: nicht erreichbar ({exc})") from exc
    if not raw.strip():
        raise CalendarError(f"{url}: leere Antwort")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CalendarError(f"{url}: kein gueltiges UTF-8") from exc


def unfold(text):
    """Zeilen entfalten (RFC 5545, 3.1) und Zeilenenden normalisieren."""
    lines = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line[:1] in (" ", "\t") and lines:
            lines[-1] += line[1:]
        elif line:
            lines.append(line)
    return lines


def parse_events(text, source):
    """Gibt eine Liste von Events zurueck; jedes Event ist eine Liste von Zeilen."""
    lines = unfold(text)
    if not lines or lines[0].strip() != "BEGIN:VCALENDAR":
        raise CalendarError(f"{source}: kein iCalendar (BEGIN:VCALENDAR fehlt)")
    if lines[-1].strip() != "END:VCALENDAR":
        raise CalendarError(f"{source}: unvollstaendig (END:VCALENDAR fehlt)")

    events, current = [], None
    for line in lines:
        if line == "BEGIN:VEVENT":
            if current is not None:
                raise CalendarError(f"{source}: verschachteltes VEVENT")
            current = []
        elif line == "END:VEVENT":
            if current is None:
                raise CalendarError(f"{source}: END:VEVENT ohne BEGIN")
            events.append(current)
            current = None
        elif current is not None:
            current.append(line)
    if current is not None:
        raise CalendarError(f"{source}: VEVENT nicht abgeschlossen")
    if len(events) < MIN_EVENTS_PER_SOURCE:
        raise CalendarError(f"{source}: nur {len(events)} Termine - verdaechtig wenig")
    return events


def prop_name(line):
    return re.split(r"[;:]", line, maxsplit=1)[0].upper()


def get_prop(event, name):
    for line in event:
        if prop_name(line) == name:
            return line.split(":", 1)[1] if ":" in line else ""
    return None


def set_prop(event, name, value):
    return [f"{name}:{value}" if prop_name(l) == name else l for l in event]


def with_category(event, category):
    """Setzt CATEGORIES (ersetzt vorhandene) direkt hinter SUMMARY."""
    out = []
    for line in event:
        if prop_name(line) == "CATEGORIES":
            continue
        out.append(line)
        if prop_name(line) == "SUMMARY":
            out.append(f"CATEGORIES:{category}")
    return out


# --------------------------------------------------------------------------- #
# Transformation
# --------------------------------------------------------------------------- #
def clean_title(summary):
    return re.sub(r"\s*\(§\)", "", summary).strip()


def transform(events):
    result = []
    for ev in events:
        summary = get_prop(ev, "SUMMARY")
        if summary is None or get_prop(ev, "DTSTART") is None or not get_prop(ev, "UID"):
            raise CalendarError(f"Termin ohne SUMMARY/DTSTART/UID: {ev[:3]}")
        title = clean_title(summary)
        if title in DROP_TITLES or DROP_PATTERN.match(title):
            continue

        # Kalender ist ohnehin nur Steiermark; das Jahr steht im Datum:
        # "Sommerferien Steiermark 2027" -> "Sommerferien"
        title = STRIP_SUFFIX.sub("", title)

        ev = [l for l in ev if prop_name(l) != "LOCATION"]
        ev = set_prop(ev, "SUMMARY", title)
        if title == "St. Josef":
            if get_prop(ev, "RRULE") is None:
                continue  # nur den wiederkehrenden Eintrag fuehren
            ev = set_prop(ev, "DESCRIPTION", JOSEF_DESCRIPTION)
        result.append(ev)

    josef = [e for e in result if get_prop(e, "SUMMARY") == "St. Josef"]
    if len(josef) != 1:
        raise CalendarError(f"St. Josef {len(josef)}x statt 1x vorhanden")
    return result


def sort_key(ev):
    dtstart = re.sub(r"\D", "", get_prop(ev, "DTSTART"))
    return (dtstart.ljust(14, "0"), get_prop(ev, "SUMMARY"), get_prop(ev, "UID"))


# --------------------------------------------------------------------------- #
# Ausgabe
# --------------------------------------------------------------------------- #
def fold(line):
    """Zeilen > 75 Oktette falten, ohne UTF-8-Zeichen zu zerschneiden."""
    out, chunk, size, limit = [], "", 0, 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            out.append(chunk)
            chunk, size, limit = " ", 1, 75
        chunk += ch
        size += n
    out.append(chunk)
    return "\r\n".join(out)


def render(events):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//kalender-steiermark//Feiertage + Schulferien Steiermark//DE",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{CALNAME}",
        "X-WR-CALDESC:Gesetzliche Feiertage Österreich und Schulferien Steiermark",
        "X-WR-TIMEZONE:Europe/Vienna",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for ev in events:
        if get_prop(ev, "DTSTAMP") is None:
            ev = [f"DTSTAMP:{now}"] + ev
        lines.append("BEGIN:VEVENT")
        lines.extend(ev)
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "".join(fold(l) + "\r\n" for l in lines)


def validate(text):
    """Prueft die fertige Datei. Gibt die Anzahl Termine zurueck."""
    lines = unfold(text)
    if not lines or lines[0] != "BEGIN:VCALENDAR" or lines[-1] != "END:VCALENDAR":
        raise CalendarError("Ausgabe: VCALENDAR-Rahmen fehlt")
    begins = sum(1 for l in lines if l == "BEGIN:VEVENT")
    ends = sum(1 for l in lines if l == "END:VEVENT")
    if begins != ends:
        raise CalendarError(f"Ausgabe: BEGIN:VEVENT={begins}, END:VEVENT={ends}")
    uids = [l[4:] for l in lines if l.startswith("UID:")]
    dupes = sorted({u for u in uids if uids.count(u) > 1})
    if dupes:
        raise CalendarError(f"Ausgabe: doppelte UIDs {dupes}")
    if len(uids) != begins:
        raise CalendarError(f"Ausgabe: {begins} Termine, aber {len(uids)} UIDs")
    if begins < MIN_EVENTS_TOTAL:
        raise CalendarError(f"Ausgabe: nur {begins} Termine")
    categories = sum(1 for l in lines if l.startswith("CATEGORIES:"))
    if categories != begins:
        raise CalendarError(f"Ausgabe: {begins} Termine, aber {categories} mit Kategorie")
    for bad in ("(§)", "LOCATION"):
        if any(bad in l for l in lines if not l.startswith(("DESCRIPTION", "URL"))):
            raise CalendarError(f"Ausgabe: enthaelt noch '{bad}'")
    return begins


def comparable(text):
    """Inhalt ohne DTSTAMP fuer den Aenderungsvergleich."""
    return [l for l in unfold(text) if prop_name(l) != "DTSTAMP"]


def write_if_changed(path, content):
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as fh:
            if comparable(fh.read()) == comparable(content):
                return False
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(content)
        os.replace(tmp, path)  # atomar: nie eine halbe Datei
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return True


def main(argv):
    if len(argv) == 3 and argv[1] == "--validate":
        with open(argv[2], encoding="utf-8", newline="") as fh:
            count = validate(fh.read())
        print(f"OK: {argv[2]} ist gueltig ({count} Termine, UIDs eindeutig)")
        return 0

    output = argv[1] if len(argv) > 1 else DEFAULT_OUTPUT
    events = []
    for url, category in SOURCES:
        events.extend(with_category(ev, category) for ev in parse_events(fetch(url), url))
    events = sorted(transform(events), key=sort_key)
    content = render(events)
    count = validate(content)

    if write_if_changed(output, content):
        print(f"AKTUALISIERT: {output} ({count} Termine)")
    else:
        print(f"UNVERAENDERT: {output} ({count} Termine)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except CalendarError as exc:
        print(f"FEHLER: {exc} - bestehende Datei bleibt unveraendert", file=sys.stderr)
        sys.exit(1)
