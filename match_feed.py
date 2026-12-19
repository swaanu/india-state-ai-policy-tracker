import csv
import re
from collections import Counter
from pipeline import ROOT, read_csv, report_date, state_name


def signature(row):
    source = {"Microsoft Source": "Microsoft Source Asia", "News On AIR": "Akashvani News"}
    title = re.sub(r"\W", "", row["headline"].casefold())
    return state_name(row["state"]), title, row["reported"], source.get(row["source"], row["source"])


if __name__ == "__main__":
    reviewed = {}
    for row in read_csv("reports.csv"):
        row["reported"] = report_date(row["reported"])
        reviewed[signature(row)] = row
    with (ROOT / "candidates.csv").open(encoding="utf-8-sig", newline="") as file:
        candidates = list(csv.DictReader(file))
    print(Counter(r["state"] for r in candidates))
    matched = []
    for item in candidates:
        report = reviewed.get(signature(item))
        if report:
            matched.append([item["state"], item["reported"], item["source"], item["url"],
                            report["url"], report["event_id"] or "excluded"])
    with (ROOT / "data" / "feed_matches.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["state", "published", "feed_source", "feed_link", "publisher_link", "decision"])
        writer.writerows(matched)
    print(f"{len(matched)} of {len(candidates)} feed items match reviewed articles")
