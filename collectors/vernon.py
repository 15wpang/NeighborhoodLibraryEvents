from datetime import date, datetime, timedelta

import requests

from collectors.deerfield import clean_html


FEED_URL = "https://calendar.vapld.info/events/feed/json"
LIBRARY_NAME = "Vernon Area Public Library"


def names(value):
    """Turn the feed's {"34": "Adults"} format into ["Adults"]."""
    if isinstance(value, dict):
        return [clean_html(name) for name in value.values() if name]

    return []


def collect_events(days=30, start_date=None):
    """Retrieve and organize Vernon Area Library events."""

    if start_date is None:
        start_date = date.today()

    end_date = start_date + timedelta(days=days)

    response = requests.get(
        FEED_URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    raw_events = response.json()

    if not isinstance(raw_events, list):
        raise ValueError("Unexpected Vernon feed format.")

    now = datetime.now()
    events = []

    for event in raw_events:

        if not event.get("public") or not event.get("published"):
            continue

        if not event.get("start_date"):
            continue

        start = datetime.fromisoformat(event["start_date"])

        if not start_date <= start.date() < end_date:
            continue

        can_register = bool(event.get("registration_enabled"))
        opens = event.get("registration_start")
        closes = event.get("registration_end")

        is_open = (
            can_register
            and (not opens or datetime.fromisoformat(opens) <= now)
            and (not closes or now <= datetime.fromisoformat(closes))
        )

        description = clean_html(event.get("description"))

        short_description = description
        if len(description) > 200:
            short_description = description[:200].rsplit(" ", 1)[0] + "..."

        image = event.get("image")

        events.append({
            "event_id": str(event.get("id", "")),
            "recurring_id": None,
            "title": clean_html(event.get("title")),
            "library": LIBRARY_NAME,
            "start_time": event.get("start_date"),
            "end_time": event.get("end_date"),
            "age_group": names(event.get("age_group")),
            "description": short_description,
            "long_description": description,
            "category": names(event.get("program_type")),
            "venue": names(event.get("room")),
            "event_type": None,
            "registration_open": is_open,
            "registration_url": event.get("url") if can_register else None,
            "event_url": event.get("url"),
            "total_registrants": None,
            "total_waitlist": None,
            "max_attendee": None,
            "image_url": image if isinstance(image, str) else None
        })

    return events
