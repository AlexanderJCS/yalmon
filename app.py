import datetime
from zoneinfo import ZoneInfo

from flask import Flask, render_template, send_from_directory

from pathlib import Path
from icalendar import Calendar

app = Flask(__name__)


def load_events(folder):
    events = []

    for path in Path(folder).glob("*.ics"):
        with path.open("rb") as f:
            cal = Calendar.from_ical(f.read())

        events.extend(cal.walk("VEVENT"))

    return sorted(events, key=lambda e: e.start)

SALMON_EVENTS = load_events(folder=Path("ics_data"))
UPCOMING_SALMON_FORMAT = (
    "<span class='salmon'>{SALMON_TYPE}</span> will be served for {SALMON_MEALTIME} "
    "on {SALMON_DATE} at: <span class='colleges'>{SALMON_COLLEGES}."
)

def next_salmon():
    now = datetime.datetime.now(ZoneInfo("America/New_York"))

    event = None
    for salmon_event in SALMON_EVENTS:
        if salmon_event.end <= now:
            continue

        return salmon_event

    return event


def salmon_str():
    upcoming = next_salmon()

    if upcoming is None:
        return "No upcoming salmon :("

    return UPCOMING_SALMON_FORMAT.format(
        SALMON_TYPE=upcoming.summary.replace("Yalmon -", ""),
        SALMON_MEALTIME=upcoming["X-MEALTIME"],
        SALMON_DATE=upcoming.start.astimezone(
            ZoneInfo("America/New_York")
        ).strftime("%B %-d, %Y"),
        SALMON_COLLEGES=upcoming.location
    )


@app.route("/")
def index():
    return render_template(
        "index.html",
        NEXT_SALMON_STR=salmon_str()
    )


@app.route("/calendar-2026-fall.ics")
def calendar_feed():
    return send_from_directory(
        "ics_data",
        "2026-fall.ics",
        mimetype="text/calendar",
        as_attachment=False
    )


@app.route("/download-2026-fall.ics")
def calendar_download():
    return send_from_directory(
        "ics_data",
        "2026-fall.ics",
        mimetype="text/calendar",
        as_attachment=True,
        download_name="Yalmon-Fall-2026.ics"
    )


if __name__ == '__main__':
    app.run()
