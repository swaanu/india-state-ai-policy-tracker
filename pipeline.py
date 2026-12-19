import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
STATES = {
    "odisha": "Odisha", "od": "Odisha", "orissa": "Odisha",
    "maharashtra": "Maharashtra", "mh": "Maharashtra", "maha": "Maharashtra",
    "tamilnadu": "Tamil Nadu", "tn": "Tamil Nadu"
}


def state_name(value):
    key = re.sub(r"[\s.-]", "", value.lower())
    if key not in STATES:
        raise ValueError(f"Check state: {value}")
    return STATES[key]


def report_date(value):
    clean = re.sub(r"(?<=\d)(st|nd|rd|th)\b|,", "", value.strip(), flags=re.I)
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%b %d %Y", "%B %d %Y"):
        try:
            return datetime.strptime(clean, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Check missing or approximate date: {value!r}")


def read_csv(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def build(reports, events):
    details = {e["event_id"]: e for e in events}
    if len(details) != len(events) or "" in details:
        raise ValueError("Missing or repeated event ID")
    groups = defaultdict(list)
    for row in reports:
        key = row["event_id"]
        if row["exclude_reason"]:
            if key:
                raise ValueError("An excluded report cannot have an event ID")
            continue
        if key not in details or not row["headline"] or not row["source"]:
            raise ValueError(f"Review report: {row['url']}")
        url = urlsplit(row["url"])
        if url.scheme != "https" or not url.hostname:
            raise ValueError(f"Check URL: {row['url']}")
        date = report_date(row["reported"])
        if not date.startswith("2025-"):
            raise ValueError(f"Outside sample: {date}")
        groups[key].append(dict(row, state=state_name(row["state"]), date=date))

    rows, sources = [], {}
    for key, event in details.items():
        articles = sorted(groups[key], key=lambda r: r["date"])
        if len({r["state"] for r in articles}) != 1 or not all(event.values()):
            raise ValueError(f"Check event and matching reports: {key}")
        unique = {}
        for article in articles:
            unique.setdefault(article["url"], article)
        lead = articles[0]
        rows.append(dict(state=lead["state"], title=event["title"], date=lead["date"],
                         source=lead["source"], source_url=lead["url"], summary=event["summary"],
                         category=event["category"], stage=event["stage"],
                         report_count=len(unique), event_id=key))
        sources[key] = [{k: r[k] for k in ("source", "date", "headline", "url")}
                        for r in unique.values()]
    return sorted(rows, key=lambda r: r["date"], reverse=True), sources


def main():
    rows, sources = build(read_csv("reports.csv"), read_csv("events.csv"))
    WEB.mkdir(exist_ok=True)
    with (WEB / "state_ai.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    data = json.dumps({"rows": rows, "sources": sources}, ensure_ascii=False, indent=2)
    (WEB / "data.js").write_text("const tracker = " + data + ";\n", encoding="utf-8")
    print(f"{sum(map(len, sources.values()))} reports, {len(rows)} events")


if __name__ == "__main__":
    main()
