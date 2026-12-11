import json
from datetime import datetime

from flask import Flask, render_template_string, request

from database.db import initialize_database, get_all_events


app = Flask(__name__)


PAGE = """
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Neighborhood Library Events</title>
    <style>
        body { font-family: -apple-system, sans-serif; max-width: 720px;
               margin: 0 auto; padding: 16px; }
        .event { border-bottom: 1px solid #ddd; padding: 12px 0; }
        .event h2 { font-size: 1.1rem; margin: 0 0 4px; }
        .meta { color: #555; font-size: 0.9rem; }
    </style>
</head>
<body>
    <h1>Neighborhood Library Events</h1>

    <form method="get">
        <label for="age">Age group:</label>
        <select name="age" id="age" onchange="this.form.submit()">
            <option value="">All events</option>
            {% for age in ages %}
            <option value="{{ age }}" {% if age == selected %}selected{% endif %}>
                {{ age }}
            </option>
            {% endfor %}
        </select>
    </form>

    <p>{{ events|length }} upcoming events</p>

    {% for event in events %}
    <div class="event">
        <h2>{{ event.title }}</h2>
        <div class="meta">{{ event.when }} · {{ event.library }}</div>
        <div class="meta">{{ event.ages|join(", ") }}</div>
        <p>{{ event.description }}</p>
        {% if event.event_url %}
        <a href="{{ event.event_url }}" target="_blank">Event details</a>
        {% endif %}
    </div>
    {% endfor %}
</body>
</html>
"""


def load_upcoming_events():
    """Read events from today onward and prepare them for display."""

    today = datetime.now().date()
    upcoming = []

    for event in get_all_events():

        if not event["start_time"]:
            continue

        start = datetime.fromisoformat(event["start_time"])

        if start.date() < today:
            continue

        event["when"] = start.strftime("%a, %b %d at %I:%M %p")
        event["ages"] = json.loads(event["age_group"] or "[]")
        upcoming.append(event)

    return upcoming


@app.route("/")
def home():

    events = load_upcoming_events()
    ages = sorted({age for event in events for age in event["ages"]})
    selected = request.args.get("age", "")

    if selected:
        events = [e for e in events if selected in e["ages"]]

    return render_template_string(
        PAGE, events=events, ages=ages, selected=selected
    )


if __name__ == "__main__":
    initialize_database()
    app.run(port=5001, debug=True)
