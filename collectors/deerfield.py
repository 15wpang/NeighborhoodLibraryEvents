
import json
import re
import html
from datetime import date

import requests


API_URL = "https://deerfield.libnet.info/eeventcaldata"
LIBRARY_NAME = "Deerfield Public Library"


def clean_html(value):
    """Remove HTML tags and clean event descriptions."""
    if not value:
        return ""

    value = html.unescape(str(value))
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def split_values(value):
    """Convert API lists or text into a consistent list."""
    if not value:
        return []

    if isinstance(value, list):
        return [
            clean_html(item)
            for item in value
            if item
        ]

    if isinstance(value, dict):
        return [
            clean_html(v)
            for v in value.values()
            if v
        ]

    return [
        clean_html(item)
        for item in str(value).split(",")
        if item.strip()
    ]


def collect_events(days=30, start_date=None):
    """
    Retrieve and organize Deerfield Library events.

    Args:
        days: Number of days to retrieve.
        start_date: Starting date for event collection.

    Returns:
        A list of normalized event dictionaries.
    """

    if start_date is None:
        start_date = date.today()

    params = {
        "event_type": 0,
        "req": json.dumps({
            "private": False,
            "date": start_date.isoformat(),
            "days": days
        })
    }

    response = requests.get(
        API_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    raw_events = response.json()

    if not isinstance(raw_events, list):
        raise ValueError("Unexpected Deerfield API response format.")

    events = []

    for event in raw_events:

        normalized_event = {
            "event_id": str(event.get("id", "")),
            "recurring_id": event.get("recurring_id"),

            "title": clean_html(
                event.get("title", "")
            ),

            "library": LIBRARY_NAME,

            "start_time": event.get("raw_start_time"),
            "end_time": event.get("raw_end_time"),

            "age_group": split_values(
                event.get("ages") or event.get("agesArray")
            ),

            "description": clean_html(
                event.get("description", "")
            ),

            "long_description": clean_html(
                event.get("long_description", "")
            ),

            "category": split_values(
                event.get("tags") or event.get("tagsArray")
            ),

            "venue": split_values(
                event.get("venues")
            ),

            "event_type": event.get("event_type"),

            "registration_open": event.get("allow_reg"),

            "registration_url": event.get("reg_url"),

            "event_url": event.get("url"),

            "total_registrants": event.get("total_registrants"),

            "total_waitlist": event.get("total_waitlist"),

            "max_attendee": event.get("max_attendee"),

            "image_url": event.get("image")
        }

        events.append(normalized_event)

    return events
