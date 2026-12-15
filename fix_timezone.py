"""Download the GO Calendar feed and pin its local (floating) times to Eastern Time.

The source feed writes event times like DTSTART:20261216T180000 with no time zone,
meaning "6 PM wherever you are". Google Calendar reads those as UTC instead, so they
show up hours early. This rewrites them as DTSTART;TZID=America/New_York:... and
marks the whole calendar as Eastern so Google shows them at the right time.
"""

import re
import sys
import urllib.request

SOURCE = "https://github.com/othyn/go-calendar/releases/latest/download/gocal.ics"
TZ = "America/New_York"
OUTPUT = sys.argv[1] if len(sys.argv) > 1 else "gocal-eastern.ics"

VTIMEZONE = [
    "BEGIN:VTIMEZONE",
    f"TZID:{TZ}",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:-0500",
    "TZOFFSETTO:-0400",
    "TZNAME:EDT",
    "DTSTART:19700308T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:-0400",
    "TZOFFSETTO:-0500",
    "TZNAME:EST",
    "DTSTART:19701101T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
]

FLOATING = re.compile(r"^(DTSTART|DTEND):(\d{8}T\d{6})$")


def main() -> None:
    with urllib.request.urlopen(SOURCE, timeout=60) as resp:
        text = resp.read().decode("utf-8")

    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0] != "BEGIN:VCALENDAR" or "BEGIN:VEVENT" not in lines:
        sys.exit("Source feed does not look like a calendar; leaving the old file in place.")

    out = []
    fixed = 0
    for line in lines:
        if line == "BEGIN:VEVENT" and VTIMEZONE[0] not in out:
            out.extend(VTIMEZONE)
        m = FLOATING.match(line)
        if m:
            out.append(f"{m.group(1)};TZID={TZ}:{m.group(2)}")
            fixed += 1
        elif line.startswith(("NAME:", "X-WR-CALNAME:")):
            out.append(line + " (Eastern)")
        else:
            out.append(line)
        if line == "BEGIN:VCALENDAR":
            out.append(f"X-WR-TIMEZONE:{TZ}")

    with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(out))

    print(f"Wrote {OUTPUT}: {fixed} timed start/end lines pinned to {TZ}.")


if __name__ == "__main__":
    main()
