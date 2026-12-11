"""Build a phone-friendly page of children's library events."""

from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from shutil import copy
from zoneinfo import ZoneInfo

from collectors import deerfield, vernon
from config import COLLECTION_DAYS


# Age labels from both libraries that apply to children
KID_AGES = {
    "Children",
    "Children and Caregivers",
    "Early Childhood",
    "Elementary",
    "All Ages",
}

OUTPUT = Path(__file__).parent / "site" / "index.html"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="apple-mobile-web-app-title" content="Kids Events">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<title>Kids Events</title>
<style>
body { font-family: -apple-system, sans-serif; font-size: 18px;
       background: #f4f6f8; color: #1d1d1f; margin: 0 auto;
       max-width: 640px; padding: 12px; }
h1 { font-size: 1.6rem; }
h2 { font-size: 1.3rem; margin-top: 28px; }
.card { background: #fff; border-radius: 12px; padding: 14px;
        margin-bottom: 12px; }
.when { font-weight: bold; color: #0a5c99; }
.title { font-size: 1.15rem; font-weight: bold; margin: 4px 0; }
.small { color: #555; font-size: 0.95rem; }
a.button { display: inline-block; margin-top: 10px; padding: 12px 18px;
           background: #0a5c99; color: #fff; border-radius: 8px;
           text-decoration: none; }
</style>
</head>
<body>
<h1>Kids Library Events</h1>
<p class="small">Updated __UPDATED__</p>
__CONTENT__
</body>
</html>
"""


def needs_signup(event):
    flag = str(event.get("registration_open")).lower()
    return bool(event.get("registration_url")) or flag in ("1", "true")


def make_card(event, start):
    when = start.strftime("%a, %b %-d · %-I:%M %p")
    link = event.get("registration_url") or event.get("event_url")
    label = "Details"
    note = ""

    if needs_signup(event):
        label = "Details and sign up"
        note = '<div class="small">Registration required</div>'

    button = ""
    if link:
        button = f'<a class="button" href="{escape(link)}">{label}</a>'

    return (
        '<div class="card">'
        f'<div class="when">{when}</div>'
        f'<div class="title">{escape(event["title"])}</div>'
        f'<div class="small">{escape(event["library"])}</div>'
        f'<div class="small">{escape(event.get("description") or "")}</div>'
        f'{note}{button}</div>'
    )


def main():
    now = datetime.now(ZoneInfo("America/Chicago"))
    today = now.date()

    # The coming Saturday and Sunday (or the current weekend)
    sunday = today + timedelta(days=6 - today.weekday())
    weekend = {sunday - timedelta(days=1), sunday}

    events = []
    for collector in (deerfield, vernon):
        events += collector.collect_events(
            days=COLLECTION_DAYS, start_date=today
        )

    sections = {"Today": [], "This weekend": [], "Coming up": []}

    for event in sorted(events, key=lambda e: e["start_time"] or ""):

        if not event["start_time"]:
            continue

        if not KID_AGES.intersection(event["age_group"]):
            continue

        start = datetime.fromisoformat(event["start_time"])

        if start.date() < today:
            continue

        if start.date() == today:
            name = "Today"
        elif start.date() in weekend:
            name = "This weekend"
        else:
            name = "Coming up"

        sections[name].append(make_card(event, start))

    content = ""
    for name, cards in sections.items():
        if cards:
            content += f"<h2>{name}</h2>" + "".join(cards)

    page = PAGE.replace("__UPDATED__", now.strftime("%b %-d, %-I:%M %p"))
    page = page.replace("__CONTENT__", content or "<p>No events found.</p>")

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    copy(Path(__file__).parent / "apple-touch-icon.png", OUTPUT.parent)

    count = sum(len(cards) for cards in sections.values())
    print(f"Built page with {count} children's events.")


if __name__ == "__main__":
    main()
