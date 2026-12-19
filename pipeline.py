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
ALL_STATES = {
    "andhrapradesh": "Andhra Pradesh", "ap": "Andhra Pradesh",
    "arunachalpradesh": "Arunachal Pradesh", "ar": "Arunachal Pradesh",
    "assam": "Assam", "as": "Assam",
    "bihar": "Bihar", "br": "Bihar", "बिहार": "Bihar",
    "chhattisgarh": "Chhattisgarh", "cg": "Chhattisgarh",
    "goa": "Goa", "ga": "Goa",
    "gujarat": "Gujarat", "gj": "Gujarat",
    "haryana": "Haryana", "hr": "Haryana",
    "himachalpradesh": "Himachal Pradesh", "hp": "Himachal Pradesh",
    "jharkhand": "Jharkhand", "jh": "Jharkhand",
    "karnataka": "Karnataka", "ka": "Karnataka",
    "kerala": "Kerala", "kl": "Kerala",
    "madhyapradesh": "Madhya Pradesh", "mp": "Madhya Pradesh",
    "maharashtra": "Maharashtra", "mh": "Maharashtra", "maha": "Maharashtra",
    "manipur": "Manipur", "mn": "Manipur",
    "meghalaya": "Meghalaya", "ml": "Meghalaya",
    "mizoram": "Mizoram", "mz": "Mizoram",
    "nagaland": "Nagaland", "nl": "Nagaland",
    "odisha": "Odisha", "od": "Odisha", "orissa": "Odisha",
    "punjab": "Punjab", "pb": "Punjab",
    "rajasthan": "Rajasthan", "rj": "Rajasthan",
    "sikkim": "Sikkim", "sk": "Sikkim",
    "tamilnadu": "Tamil Nadu", "tn": "Tamil Nadu",
    "telangana": "Telangana", "tg": "Telangana", "ts": "Telangana",
    "tripura": "Tripura", "tr": "Tripura",
    "uttarpradesh": "Uttar Pradesh", "up": "Uttar Pradesh",
    "uttarakhand": "Uttarakhand", "uk": "Uttarakhand",
    "westbengal": "West Bengal", "wb": "West Bengal",
    "delhi": "Delhi", "dl": "Delhi", "nctofdelhi": "Delhi", "gnctd": "Delhi",
    "jammuandkashmir": "Jammu and Kashmir", "jk": "Jammu and Kashmir",
    "ladakh": "Ladakh", "la": "Ladakh",
    "chandigarh": "Chandigarh", "ch": "Chandigarh",
    "puducherry": "Puducherry", "py": "Puducherry",
}

STATES = {k: v for k, v in ALL_STATES.items() if v in {
    "Assam", "Bihar", "Madhya Pradesh", "Maharashtra",
    "Odisha", "Tamil Nadu", "Uttar Pradesh"
}}

DELHI_STATE_RE = re.compile(r"\b(delhi\s+(govt|government|cabinet|cm)|gnctd|nct\s+of\s+delhi)\b", re.I)


def state_name(value, context="", sample_only=False):
    key = re.sub(r"[\s.-]", "", value.lower())
    if key == "newdelhi":
        if not DELHI_STATE_RE.search(context):
            raise ValueError(f"Ambiguous New Delhi dateline without state actor: {value}")
        canonical = "Delhi"
    elif key in ALL_STATES:
        canonical = ALL_STATES[key]
    else:
        raise ValueError(f"Check state: {value}")
    if sample_only and canonical not in STATES.values():
        raise ValueError(f"Outside active sample: {canonical}")
    return canonical


def parse_date(value):
    text = value.strip()
    if not text:
        return "", "missing"
    clean = re.sub(r"(?<=\d)(st|nd|rd|th)\b|,", "", text, flags=re.I)
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%b %d %Y", "%B %d %Y"):
        try:
            return datetime.strptime(clean, fmt).date().isoformat(), "exact"
        except ValueError:
            continue
    for fmt in ("%B %Y", "%b %Y", "%Y-%m"):
        try:
            return datetime.strptime(clean, fmt).strftime("%Y-%m"), "month"
        except ValueError:
            continue
    if re.fullmatch(r"FY\s*20\d{2}-\d{2}", text, flags=re.I):
        return text.upper().replace(" ", ""), "fiscal_year"
    raise ValueError(f"Invalid date: {value!r}")


def report_date(value):
    iso, precision = parse_date(value)
    if precision != "exact":
        raise ValueError(f"Check missing or approximate date: {value!r}")
    return iso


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
    path = re.sub(r"^/amp/story/", "/", url.path)
    pairs = [(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() != "fbclid"]
    return url._replace(path=path, query=urlencode(pairs), fragment="").geturl()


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
    (ROOT / "ANALYSIS.md").write_text(
        summary(rows, sources, reports, feed=feed, clusters=clusters, dedup_stats=eval_stats),
        encoding="utf-8",
    )
    funnel = dict(
        rss_leads=len(feed),
        rss_clusters=len(clusters),
        rss_collapsed=len(feed) - len(clusters),
        reviewed=len(reports),
        excluded=sum(bool(r["exclude_reason"]) for r in reports),
        dedup_precision=eval_stats["precision"],
        dedup_recall=eval_stats["recall"],
    )
    data = dict(rows=rows, sources=sources, notes=notes, stages=STAGES, categories=PRIORITY, funnel=funnel)
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    (WEB / "data.js").write_text(f"const tracker = {payload};\n", encoding="utf-8")
    used = sum(bool(report["event_id"]) for report in reports)
    collapsed = len(feed) - len(clusters)
    print(f"{len(reports)} checked, {len(reports) - used} excluded, {used} reports, {len(rows)} actions")
    print(f"RSS dedup: {len(feed)} leads -> {len(clusters)} clusters ({collapsed} collapsed, {len(pairs)} audited pairs)")
    print(f"Reviewed dedup benchmark: P={eval_stats['precision']} R={eval_stats['recall']} (TP={eval_stats['tp']} FP={eval_stats['fp']} FN={eval_stats['fn']})")


if __name__ == "__main__":
    main()
