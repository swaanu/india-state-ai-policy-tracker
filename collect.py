import csv
import sys
from datetime import timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree

from pipeline import ROOT, STATES, read_csv

IST = timezone(timedelta(hours=5, minutes=30))


def parse_feed(xml, state):
    for item in ElementTree.fromstring(xml).findall("./channel/item"):
        title = item.findtext("title", "").strip()
        source = item.findtext("source", "").strip()
        date = item.findtext("pubDate", "")
        try:
            date = parsedate_to_datetime(date).astimezone(IST).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            date = ""
        yield [state, title.removesuffix(" - " + source), date, source,
               item.findtext("link", "").strip(), "", ""]


def collect(state):
    query = f'"{state}" ("AI" OR "artificial intelligence") (government OR cabinet OR budget) after:2024-12-31 before:2026-01-01'
    params = urlencode(dict(q=query, hl="en-IN", gl="IN", ceid="IN:en"))
    with urlopen("https://news.google.com/rss/search?" + params, timeout=12) as response:
        return list(parse_feed(response.read(), state))


if __name__ == "__main__":
    candidates = []
    for state in sorted(set(STATES.values())):
        try:
            candidates.extend(collect(state))
        except (OSError, ElementTree.ParseError) as error:
            print(state, error, file=sys.stderr)
    if not candidates:
        sys.exit("No results. Existing files are unchanged.")
    with (ROOT / "candidates.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(read_csv("reports.csv")[0].keys())
        writer.writerows(candidates)
    print(f"Review {len(candidates)} candidates before adding them to data/reports.csv")
