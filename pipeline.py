import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit

from analysis import summary
from classification import PRIORITY, STAGES, classify
from dedup import audit_reviewed, cluster_articles, export_audit

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
WEB = ROOT / "web"
STATES = {
    "odisha": "Odisha", "od": "Odisha", "orissa": "Odisha",
    "maharashtra": "Maharashtra", "mh": "Maharashtra", "maha": "Maharashtra",
    "tamilnadu": "Tamil Nadu", "tn": "Tamil Nadu",
    "assam": "Assam", "as": "Assam",
    "bihar": "Bihar", "br": "Bihar", "बिहार": "Bihar",
    "madhyapradesh": "Madhya Pradesh", "mp": "Madhya Pradesh",
    "uttarpradesh": "Uttar Pradesh", "up": "Uttar Pradesh"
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
    with (DATA / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def article_url(value):
    url = urlsplit(value.strip())
    if url.scheme != "https" or not url.hostname or url.hostname == "news.google.com":
        raise ValueError(f"Use a direct publisher URL: {value}")
    pairs = [(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() != "fbclid"]
    return url._replace(query=urlencode(pairs), fragment="").geturl()


def reviewed_reports(feed, review):
    lookup = {r["rss_id"]: r for r in feed}
    if len(lookup) != len(feed) or "" in lookup:
        raise ValueError("Missing or repeated RSS ID")
    reports = {}
    for row in review:
        ref = row["rss_id"]
        if ref and ref not in lookup:
            raise ValueError(f"Unknown RSS item: {ref}")
        item = lookup.get(ref, {})
        title = row["headline"] or item.get("headline", "")
        url = article_url(row["url"])
        date = report_date(row["reported"])
        if not title.strip() or not row["source"].strip() or not date.startswith("2025-"):
            raise ValueError(f"Check title, source and year: {url}")
        if bool(row["event_id"]) == bool(row["exclude_reason"]):
            raise ValueError(f"Choose an event or a reason for excluding {url}")
        report = dict(row, headline=title, state=state_name(row["state"]), reported=date,
                      url=url, rss_date=item.get("reported", ""))
        if url in reports and reports[url] != report:
            raise ValueError(f"Conflicting records for {url}")
        reports[url] = report
    return sorted(reports.values(), key=lambda r: (r["reported"], r["source"]))


def build(reports, events):
    details = {e["event_id"]: e for e in events}
    if not details or "" in details or len(details) != len(events):
        raise ValueError("Missing or repeated event ID")
    groups = defaultdict(list)
    for row in reports:
        if row["exclude_reason"]:
            continue
        keys = {key.strip() for key in row["event_id"].split("|")}
        for key in keys:
            if key not in details:
                raise ValueError(f"Unknown event: {key}")
            groups[key].append(row)

    rows, sources = [], {}
    for key, event in details.items():
        articles = sorted(groups[key], key=lambda r: (r["reported"], r["source"]))
        if len({r["state"] for r in articles}) != 1:
            raise ValueError(f"Missing reports or conflicting states: {key}")
        if not all(event[k] for k in ("title", "summary", "categories", "evidence")):
            raise ValueError(f"Check event details: {key}")
        lead = articles[0]
        rows.append(dict(state=lead["state"], title=event["title"], date=lead["reported"],
                         source=lead["source"], source_url=lead["url"], summary=event["summary"],
                         **classify(event),
                         report_count=len(articles), event_id=key))
        sources[key] = [dict(source=r["source"], date=r["reported"], headline=r["headline"],
                             url=r["url"]) for r in articles]
    return sorted(rows, key=lambda r: r["date"], reverse=True), sources


def main():
    feed = read_csv("rss.csv")
    reports = reviewed_reports(feed, read_csv("review.csv"))
    events = read_csv("events.csv")
    rows, sources = build(reports, events)
    notes = {row["event_id"]: row["note"] for row in events}
    WEB.mkdir(exist_ok=True)
    write_csv(DATA / "reports.csv", reports)
    write_csv(WEB / "state_ai.csv", rows)
    clusters, pairs = cluster_articles(feed)
    export_audit(DATA / "dedup_audit.csv", pairs)
    eval_stats = audit_reviewed(reports)
    (ROOT / "ANALYSIS.md").write_text(summary(rows, sources, reports), encoding="utf-8")
    data = dict(rows=rows, sources=sources, notes=notes, stages=STAGES, categories=PRIORITY)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    (WEB / "data.js").write_text(f"const tracker = {payload};\n", encoding="utf-8")
    used = sum(bool(report["event_id"]) for report in reports)
    collapsed = len(feed) - len(clusters)
    print(f"{len(reports)} checked, {len(reports) - used} excluded, {used} reports, {len(rows)} actions")
    print(f"RSS dedup: {len(feed)} leads -> {len(clusters)} clusters ({collapsed} collapsed, {len(pairs)} audited pairs)")
    print(f"Reviewed dedup benchmark: P={eval_stats['precision']} R={eval_stats['recall']} (TP={eval_stats['tp']} FP={eval_stats['fp']} FN={eval_stats['fn']})")


if __name__ == "__main__":
    main()
