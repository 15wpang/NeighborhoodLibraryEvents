"""Build a phone-friendly page of children's library events."""

from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from shutil import copy, rmtree
import re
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
CAL_DIR = OUTPUT.parent / "cal"

import random


def star_shadows(count, seed):
    """Random star positions for the night-sky background."""
    rng = random.Random(seed)
    stars = []
    while len(stars) < count:
        x, y = rng.uniform(0, 100), rng.uniform(0, 100)
        if y < 24 and x < 85:  # keep the title area clear
            continue
        stars.append(f"{x:.1f}vw {y:.1f}vh 0 {rng.choice([0, 0, 1])}px #fff")
    return ",".join(stars)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="apple-mobile-web-app-title" content="Kids Events">
<meta name="theme-color" content="#0a0f2c">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<title>Kids Events</title>
<style>
:root { color-scheme: dark; }
html { background: linear-gradient(180deg, #0a0f2c 0%, #1b1a4a 55%,
                                   #3a2468 100%) fixed;
       min-height: 100%; }
body { font-family: -apple-system, sans-serif; font-size: 18px;
       background: transparent; color: #f3f1ff; margin: 0 auto;
       max-width: 640px; padding: 12px; }
body::before { content: ""; position: fixed; top: 0; left: 0; width: 2px;
               height: 2px; border-radius: 50%; z-index: -2;
               box-shadow: __STARS_A__; }
body::after { content: ""; position: fixed; top: 0; left: 0; width: 3px;
              height: 3px; border-radius: 50%; z-index: -2; opacity: .9;
              box-shadow: __STARS_B__;
              animation: twinkle 4s ease-in-out infinite alternate; }
.moon { position: fixed; top: 20px; right: 20px; width: 42px; height: 42px;
        border-radius: 50%; z-index: -1;
        background: radial-gradient(circle at 35% 35%, #fffbe8, #f1de9c);
        box-shadow: 0 0 26px 6px rgba(247, 233, 168, .35); }
@keyframes twinkle { from { opacity: .25; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { body::after { animation: none; } }
h1 { font-size: 1.6rem; }
h2 { font-size: 1.3rem; margin-top: 28px; color: #ffd66b; }
.card { background: rgba(32, 30, 82, .82); border: 1px solid #4a4a9a;
        border-radius: 14px; padding: 14px; margin-bottom: 12px; }
.when { font-weight: bold; color: #9fd3ff; }
.title { font-size: 1.15rem; font-weight: bold; margin: 4px 0; }
.small { color: #c5c3e8; font-size: 0.95rem; }
a.button { display: inline-block; margin-top: 10px; padding: 12px 18px;
           background: #5560e0; color: #fff; border-radius: 8px;
           text-decoration: none; }
.row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
a.button.alt { background: transparent; color: #c3ccff;
               border: 2px solid #8f9cf5; }
label.pick { display: flex; align-items: center; gap: 10px; margin-top: 12px;
             font-size: 1rem; }
label.pick input { width: 26px; height: 26px; }
#bar { position: sticky; bottom: 0; background: rgba(18, 17, 52, .95);
       padding: 10px; border-top: 1px solid #4a4a9a; text-align: center; }
#bar button { font-size: 1.05rem; padding: 14px 20px; border: 0;
              border-radius: 8px; background: #5560e0; color: #fff; }
#bar button:disabled { background: #3b3b72; color: #9a99c4; }
</style>
</head>
<body>
<div class="moon"></div>
<h1>Kids Library Events</h1>
<p class="small">Updated __UPDATED__</p>
__CONTENT__
<div id="bar">
<button id="addAll" disabled>Add checked to Calendar</button>
</div>
<script>
const boxes = [...document.querySelectorAll(".pick-box")];
const btn = document.getElementById("addAll");
const KEY = "kidsEventsPicks";
let saved = [];
try { saved = JSON.parse(localStorage.getItem(KEY) || "[]"); } catch (e) {}
boxes.forEach(b => { b.checked = saved.includes(b.value); });

function refresh() {
  const n = boxes.filter(b => b.checked).length;
  btn.disabled = n === 0;
  btn.textContent = n ? "Add " + n + " checked to Calendar"
                       : "Add checked to Calendar";
  try {
    localStorage.setItem(KEY, JSON.stringify(
      boxes.filter(b => b.checked).map(b => b.value)));
  } catch (e) {}
}
boxes.forEach(b => b.addEventListener("change", refresh));
refresh();

btn.addEventListener("click", async () => {
  const parts = [];
  for (const b of boxes.filter(b => b.checked)) {
    const text = await (await fetch(b.value)).text();
    const m = text.match(/BEGIN:VEVENT[\\s\\S]*END:VEVENT/);
    if (m) parts.push(m[0]);
  }
  const ics = "BEGIN:VCALENDAR\\r\\nVERSION:2.0\\r\\nPRODID:-//Kids Events//EN\\r\\n"
    + parts.join("\\r\\n") + "\\r\\nEND:VCALENDAR\\r\\n";
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([ics], {type: "text/calendar"}));
  link.download = "kids-events.ics";
  document.body.appendChild(link);
  link.click();
  link.remove();
});
</script>
</body>
</html>
"""


def ics_escape(text):
    text = str(text).replace("\\", "\\\\").replace(";", "\\;")
    text = text.replace(",", "\\,")
    return text.replace("\r", "").replace("\n", "\\n")


def fold(line):
    """Calendar files must wrap lines longer than 75 bytes."""
    out = []
    while len(line.encode("utf-8")) > 74:
        cut = 74
        while len(line[:cut].encode("utf-8")) > 74:
            cut -= 1
        out.append(line[:cut])
        line = " " + line[cut:]
    out.append(line)
    return "\r\n".join(out)


def make_ics(event, start):
    """Build one calendar entry with a reminder 1 day before."""
    try:
        end = datetime.fromisoformat(event["end_time"])
        if end <= start:
            raise ValueError
    except (TypeError, ValueError):
        end = start + timedelta(hours=1)

    uid = re.sub(r"[^A-Za-z0-9]", "", event["library"] + event["event_id"])
    place = ", ".join([event["library"]] + list(event.get("venue") or []))
    link = event.get("event_url") or ""
    details = (event.get("description") or "") + ("\n" + link if link else "")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}@kidsevents",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}",
        f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}",
        f"SUMMARY:{ics_escape(event['title'])}",
        f"LOCATION:{ics_escape(place)}",
        f"DESCRIPTION:{ics_escape(details)}",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{ics_escape(event['title'])}",
        "TRIGGER:-P1D",
        "END:VALARM",
        "END:VEVENT",
    ]
    return uid, "\r\n".join(fold(line) for line in lines)


def write_ics(uid, body):
    CAL_DIR.mkdir(parents=True, exist_ok=True)
    text = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Kids Events//EN\r\n"
    text += body + "\r\nEND:VCALENDAR\r\n"
    (CAL_DIR / f"{uid}.ics").write_text(text, encoding="utf-8", newline="")
    return f"cal/{uid}.ics"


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

    uid, body = make_ics(event, start)
    ics_path = write_ics(uid, body)

    button = ""
    if link:
        button = f'<a class="button" href="{escape(link)}">{label}</a> '
    button += f'<a class="button alt" href="{ics_path}">Add to calendar</a>'

    return (
        '<div class="card">'
        f'<div class="when">{when}</div>'
        f'<div class="title">{escape(event["title"])}</div>'
        f'<div class="small">{escape(event["library"])}</div>'
        f'<div class="small">{escape(event.get("description") or "")}</div>'
        f'{note}<div class="row">{button}</div>'
        '<label class="pick"><input type="checkbox" class="pick-box" '
        f'value="{ics_path}"> I am interested</label></div>'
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

    rmtree(CAL_DIR, ignore_errors=True)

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
    page = page.replace("__STARS_A__", star_shadows(70, 7))
    page = page.replace("__STARS_B__", star_shadows(30, 21))
    page = page.replace("__CONTENT__", content or "<p>No events found.</p>")

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    copy(Path(__file__).parent / "apple-touch-icon.png", OUTPUT.parent)

    count = sum(len(cards) for cards in sections.values())
    print(f"Built page with {count} children's events.")


if __name__ == "__main__":
    main()
