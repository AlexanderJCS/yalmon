from icalendar import Calendar

PATH = "ics_data/2026-fall.ics"


def main():
    with open(PATH, "rb") as f:
        cal = Calendar.from_ical(f.read())

    for event in cal.events:
        print(event.get("summary"))
        print(event.get("location"))
        print(event.get("dtstart"))
        print(event.get("dtend"))
        print("\n")

if __name__ == "__main__":
    main()
