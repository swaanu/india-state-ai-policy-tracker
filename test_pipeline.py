import unittest
from collect import new_items, parse_feed
from pipeline import build, read_csv, report_date, reviewed_reports, state_name


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.feed = read_csv("rss.csv")
        self.review = read_csv("review.csv")
        self.events = read_csv("events.csv")

    def test_aliases(self):
        for name in ["TN", "T.N.", "Tamil-Nadu", "tamil nadu"]:
            self.assertEqual(state_name(name), "Tamil Nadu")
        with self.assertRaises(ValueError):
            state_name("Unknown")

    def test_dates(self):
        self.assertEqual(report_date("22nd May, 2025"), "2025-05-22")
        for date in ["", "May 2025", "31 Feb 2025", "01/02/25"]:
            with self.assertRaises(ValueError):
                report_date(date)

    def test_duplicate_link(self):
        article = self.review[0]
        duplicate = dict(article, url=article["url"] + "?utm_source=email#content")
        self.assertEqual(len(reviewed_reports([], [article, duplicate])), 1)

    def test_conflicting_decisions(self):
        article = self.review[0]
        with self.assertRaises(ValueError):
            reviewed_reports([], [article, dict(article, event_id="other")])

    def test_state_conflict(self):
        self.review[0]["state"] = "Odisha"
        with self.assertRaises(ValueError):
            build(reviewed_reports(self.feed, self.review), self.events)

    def test_event_groups(self):
        reports = reviewed_reports(self.feed, self.review)
        rows, sources = build(reports, self.events)
        self.assertEqual(len(rows), len(self.events))
        self.assertEqual(len(sources["crimeos-announcement"]), 3)
        self.assertEqual(sources["odisha-policy"][0]["date"], "2025-05-28")
        self.assertIn("mission-portal", sources)
        included = {r["url"] for r in reports if not r["exclude_reason"]}
        self.assertEqual({r["url"] for group in sources.values() for r in group}, included)
        self.assertEqual(sum(r["report_count"] for r in rows), len(included))

    def test_publisher_date(self):
        reports = reviewed_reports(self.feed, self.review)
        health = next(r for r in reports if r["rss_id"] == "R099")
        self.assertEqual(health["reported"], "2025-09-16")
        self.assertEqual(health["rss_date"], "2025-09-17")

    def test_unreviewed_items(self):
        saved = reviewed_reports(self.feed, self.review)
        self.feed.append({"rss_id": "R999", "headline": "New story"})
        self.assertEqual(saved, reviewed_reports(self.feed, self.review))

    def test_rss(self):
        xml = b"""<rss><channel><item><title>Example - News</title><source>News</source>
        <link>https://example.org/article</link>
        <pubDate>Wed, 28 May 2025 21:00:00 GMT</pubDate></item><item/></channel></rss>"""
        first, second = parse_feed(xml, "Odisha")
        self.assertEqual(first[1:3], ["Example", "2025-05-29"])
        self.assertEqual(second[2], "")
        self.assertEqual(len(list(new_items([], [first, first, second]))), 1)


if __name__ == "__main__":
    unittest.main()
