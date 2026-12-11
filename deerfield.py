
import requests
from datetime import date, timedelta
from bs4 import BeautifulSoup


API_URL = "https://deerfield.libnet.info/eeventcaldata"

LIBRARY_NAME = "Deerfield Public Library"


def clean_html(value):
    """Convert HTML descriptions into readable text."""
    if not value:
        return ""

    return BeautifulSoup(value, "html.parser").get_text(
        separator=" ",
        strip=True
    )


def split_values(value):
    """Convert comma-separated values into a list."""
    if not value:
        return []

    return [item.strip() for item in value.split(",") if item.strip()]


def collect_events(days=30, start_date=None):
    """
    Retrieve Deerfield Library events.

    Returns a list of standardized event dictionaries.
    """

    if start_date is None:
        start_date = date.today()

    options = {
        "private": False,
        "date": start_date.isoformat(),
        "days": days
    }

    params = {
        "event_type": "0",
        "req": __import__("json").dumps(options)
    }

    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )

    response.raise_for_status()

    raw_events = response.json()

    if not isinstance(raw_events, list):
        raise ValueError("Unexpected Deerfield API response.")

    events = []

    for event in raw_events:

        normalized_event = {
            "event_id": event.get("id"),
            "recurring_id": event.get("recurring_id"),

            "title": event.get("title", "").strip(),
            "library": event.get("library") or LIBRARY_NAME,

            "start_time": event.get("raw_start_time"),
            "end_time": event.get("raw_end_time"),

            "age_group": split_values(event.get("ages")),
            "description": clean_html(event.get("description")),
            "long_description": clean_html(
                event.get("long_description")
            ),

            "category": split_values(event.get("tags")),

            "venue": event.get("venues"),
            "event_type": event.get("event_type"),

            "event_url": event.get("url"),

            "registration_open": (
                event.get("allow_reg") == "1"
            ),

            "registration_url": event.get("reg_url") or None,

            "total_registrants": int(
                event.get("total_registrants") or 0
            ),

            "total_waitlist": int(
                event.get("total_waitlist") or 0
            ),

            "max_attendees": int(
                event.get("max_attendee") or 0
            ),

            "image_url": event.get("image") or None,

            "last_updated": date.today().isoformat()
        }

        events.append(normalized_event)

    return events
