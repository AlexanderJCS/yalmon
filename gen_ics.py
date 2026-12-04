import pickle
import uuid

import requests
import datetime
from tqdm import tqdm
from pathlib import Path
from zoneinfo import ZoneInfo
from icalendar import Calendar, Event

endpoint = "https://yalehospitality.api.nutrislice.com/menu/api/weeks/school/{college}/menu-type/{meal}/{year}/{month}/{day}/?format=json"

SEMESTER = "fall"
YEAR = 2026

SEMESTER_RANGES = {
    "fall": {
        "start": {
            "month": 8,
            "day": 1
        },
        "end": {
            "month": 12,
            "day": 25
        }
    },
    "spring": {
        "start": {
            "month": 1,
            "day": 1
        },
        "end": {
            "month": 6,
            "day": 1
        }
    }
}

COLLEGES = [
    "benjamin-franklin-college",
    "berkeley-college",
    "branford-college",
    "davenport-college",
    "ezra-stiles-college",
    "hopper-college",
    "jonathan-edwards-college",
    "morse-college",
    "pauli-murray-college",
    "pierson-college",
    "saybrook-college",
    "silliman-college",
    "timothy-dwight-college",
    "trumbull-college"
]

MEALTIME = [
    "breakfast",
    "lunch",
    "dinner"
]

LATE_MEAL_COLLEGES = {
    "davenport-college",
    "jonathan-edwards-college",
    "pierson-college",
    "timothy-dwight-college",
    "trumbull-college"
}

HOT_BREAKFAST_COLLEGES = {
    "benjamin-franklin-college",
    "branford-college",
    "ezra-stiles-college",
    "morse-college",
    "silliman-college"
}

WEEKEND_BREAKFAST_COLLEGES = {
    "ezra-stiles-college",
    "hopper-college",
    "morse-college"
}

EXTENDED_DINNER_COLLEGES = {
    "morse-college",
    "ezra-stiles-college"
}

TIMEZONE = ZoneInfo("America/New_York")


def time_range(start_hour, start_minute, end_hour, end_minute):
    return (
        datetime.time(start_hour, start_minute, tzinfo=TIMEZONE),
        datetime.time(end_hour, end_minute, tzinfo=TIMEZONE)
    )


def get_mealtime_times(college, mealtime, date):
    weekend = is_weekend(date)
    friday = date.weekday() == 4

    if mealtime == "brunch":
        return time_range(11, 0, 13, 30)

    if mealtime == "breakfast":
        if weekend:
            if college in WEEKEND_BREAKFAST_COLLEGES:
                return time_range(8, 0, 10, 30)
            return None

        if college in HOT_BREAKFAST_COLLEGES:
            return time_range(7, 30, 11, 0)

        return time_range(8, 0, 11, 0)

    if mealtime == "lunch":
        if weekend:
            return time_range(11, 0, 13, 30)

        if friday and college == "hopper-college":
            return time_range(11, 30, 14, 30)

        if college in LATE_MEAL_COLLEGES:
            return time_range(12, 0, 14, 0)

        return time_range(11, 30, 13, 30)

    if mealtime == "dinner":
        if weekend:
            return time_range(17, 0, 19, 0)

        if college in EXTENDED_DINNER_COLLEGES:
            return time_range(17, 0, 20, 0)

        if friday:
            return time_range(17, 0, 19, 0)

        if college in LATE_MEAL_COLLEGES:
            return time_range(17, 30, 20, 0)

        return time_range(17, 0, 19, 30)

    raise ValueError(f"Unknown mealtime: {mealtime}")


def make_request(college, meal, year, month, day):
    return requests.get(
        endpoint.format(college=college, meal=meal, year=str(year), month=str(month), day=str(day))
    ).json()


def meals_from_data(data):
    meals = []

    for day in data.get("days", []):
        date = datetime.date.fromisoformat(day["date"])

        for meal in day["menu_items"]:
            if meal.get("food") is None:
                continue

            meals.append({
                "date": date,
                "meal": meal["food"].get("name")
            })

    return meals


def add_column(old_list, col_name, col_val):
    for item in old_list:
        item[col_name] = col_val


def week_meals(date: datetime.date):
    meals = []

    for college in COLLEGES:
        for mealtime in MEALTIME:
            data = make_request(college, mealtime, date.year, date.month, date.day)
            college_meals = meals_from_data(data)
            add_column(college_meals, "college", college)
            add_column(college_meals, "mealtime", mealtime)
            meals.extend(college_meals)

    return meals


def is_weekend(date):
    return date.weekday() >= 5


def weeks_in_semester(year: int, semester_range: dict):
    start = datetime.date(year=year, month=semester_range["start"]["month"], day=semester_range["start"]["day"])
    end = datetime.date(year=year, month=semester_range["end"]["month"], day=semester_range["end"]["day"])

    semester_week_dates = []

    while start <= end:
        semester_week_dates.append(start)
        start += datetime.timedelta(days=7)

    return semester_week_dates


def semester_meals(year: int, semester_code: str, cache_path=Path("./cache")):
    cache_file = cache_path / f"{year}_{semester_code}.pickle"

    if cache_path.is_dir() and cache_file.is_file():
        with open(cache_file, "rb") as f:
            return pickle.load(f)

    meals = []
    weeks = weeks_in_semester(year, SEMESTER_RANGES[semester_code])

    for week in tqdm(weeks):
        meals.extend(week_meals(week))

    cache_path.mkdir(parents=True, exist_ok=True)
    with open(cache_file, "wb") as f:
        pickle.dump(meals, f)

    return meals


def filter_salmon(meals):
    return [
        meal
        for meal in meals
        if "salmon" in meal["meal"].lower() and
            "accompaniments" not in meal["meal"].lower() and # "Accompaniments Smoked Salmon" is NOT what I want when I say I want salmon.
            "cream cheese" not in meal["meal"].lower()  # I don't want cream cheese either!
    ]


def groupby_mealtimes(meals):
    meals_by_college = {}

    for meal in meals:
        key = (
            meal["date"],
            meal["mealtime"],
            meal["college"]
        )
        meals_by_college.setdefault(key, set()).add(meal["meal"])

    meals_by_mealtimes = {}

    for (date, mealtime, college), menu_items in meals_by_college.items():
        combined_meal = list_to_english(list(menu_items))

        times = get_mealtime_times(college, mealtime, date)

        if times is None:
            continue

        start_time, end_time = times

        key = (date, mealtime, combined_meal)

        meals_by_mealtimes.setdefault(key, []).append({
            "date": date,
            "mealtime": mealtime,
            "college": college,
            "meal": combined_meal,
            "start_time": start_time,
            "end_time": end_time
        })

    return meals_by_mealtimes


def list_to_english(lst):
    english = ""
    for i, item in enumerate(sorted(lst)):
        if i == len(lst) - 1 and i > 1:
            english += f", and {item}"
        elif i == len(lst) - 1 and i == 1:  # only two items
            english += f" and {item}"
        elif i == 0:
            english += item
        else:
            english += f", {item}"

    return english


def cal_event_from_group(group: list[dict]):
    date = group[0]["date"]
    mealtime = group[0]["mealtime"]
    menu_item = group[0]["meal"]
    start_time = min(item["start_time"] for item in group)
    end_time = max(item["end_time"] for item in group)

    locations = [
        item["college"].replace("-college", "").replace("-", " ").title()
        for item in group
    ]

    locations_english = list_to_english(locations)

    start = datetime.datetime.combine(date, start_time)
    end = datetime.datetime.combine(date, end_time)

    event = Event()
    event.add("summary", f"Yalmon - {menu_item}")
    event.add("location", locations_english)
    event.add("dtstart", start.astimezone(datetime.timezone.utc))
    event.add("dtend", end.astimezone(datetime.timezone.utc))
    event.add("x-mealtime", mealtime)

    event.add("uid", str(uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"yalmon:{date}:{mealtime}:{menu_item}"
    )))

    event.add("dtstamp", datetime.datetime.now(datetime.timezone.utc))

    return event


def add_brunch(meals: list[dict]) -> None:
    """
    Converts all weekend meals from breakfast to brunch. Modifies in-place.
    """

    for meal in meals:
        if is_weekend(meal["date"]):
            if meal["mealtime"] == "breakfast":
                meal["mealtime"] = "brunch"


def main():
    meals = semester_meals(YEAR, SEMESTER)
    add_brunch(meals)

    salmon_only = filter_salmon(meals)

    grouped = groupby_mealtimes(salmon_only)

    cal = Calendar()
    cal.add("prodid", "-//Yalmon//Salmon Radar//EN")
    cal.add("version", "2.0")
    cal.add("name", f"Yalmon - {SEMESTER.title()} {YEAR}")
    cal.add("x-wr-calname", "Yalmon")
    cal.add("x-wr-timezone", "America/New_York")

    for group in grouped.values():
        cal.add_component(cal_event_from_group(group))

    with open(f"ics_data/{YEAR}-{SEMESTER}.ics", "wb") as f:
        f.write(cal.to_ical())


if __name__ == "__main__":
    main()