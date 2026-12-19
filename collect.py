import csv
import sys
from datetime import timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree

from pipeline import DATA, STATES, read_csv, state_name

IST = timezone(timedelta(hours=5, minutes=30))


def parse_feed(xml, state):
    for item in ElementTree.fromstring(xml).findall("./channel/item"):
        title = " ".join(item.findtext("title", "").split())
        source = item.findtext("source", "").strip()
        link = item.findtext("link", "").strip()
        try:
            stamp = parsedate_to_datetime(item.findtext("pubDate", ""))
            date = stamp.astimezone(IST).date().isoformat() if stamp.tzinfo else ""
        except (TypeError, ValueError, OverflowError):
            date = ""
        yield [state, title.removesuffix(" - " + source), date, source, link]


def collect(state):
    query = (f'"{state}" ("AI" OR "artificial intelligence") '
             '(government OR cabinet OR budget) after:2024-12-31 before:2026-01-01')
    params = urlencode(dict(q=query, hl="en-IN", gl="IN", ceid="IN:en"))
    with urlopen("https://news.google.com/rss/search?" + params, timeout=12) as page:
        return list(parse_feed(page.read(), state))


def new_items(saved, candidates):
    seen = {row["url"] for row in saved}
    number = max((int(row["rss_id"][1:]) for row in saved), default=0)
    for item in candidates:
        url = item[-1]
        if url and url not in seen:
            seen.add(url)
            number += 1
            yield [f"R{number:03}", *item]


def target_states(args):
    if not args:
        return sorted(set(STATES.values()))
    return sorted({state_name(arg, sample_only=True) for arg in args})


if __name__ == "__main__":
    candidates = []
    for state in target_states(sys.argv[1:]):
        try:
            candidates.extend(collect(state))
        except (OSError, ElementTree.ParseError) as error:
            print(state, error, file=sys.stderr)
    if not candidates:
        sys.exit("No feed results. No files changed.")
    additions = list(new_items(read_csv("rss.csv"), candidates))
    with (DATA / "rss.csv").open("a", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows(additions)
    print(f"{len(additions)} new articles in data/rss.csv. Review before publishing.")
