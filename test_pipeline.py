import unittest
from collect import parse_feed
from pipeline import build, read_csv, report_date, state_name


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.reports = read_csv("reports.csv")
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

    def test_duplicate_url(self):
        expected = build(self.reports, self.events)
        self.assertEqual(build(self.reports + [self.reports[0]], self.events), expected)

    def test_state_conflict(self):
        self.reports[0]["state"] = "Odisha"
        with self.assertRaises(ValueError):
            build(self.reports, self.events)

    def test_event_groups(self):
        rows, sources = build(self.reports, self.events)
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(row["report_count"] for row in rows), 18)
        self.assertEqual(len(sources["crimeos-announcement"]), 3)
        self.assertEqual(sources["odisha-policy"][0]["date"], "2025-05-28")
        self.assertIn("mission-portal", sources)
        self.assertEqual(len({r["url"] for group in sources.values() for r in group}), 18)

    def test_rss(self):
        xml = b"""<rss><channel><item><title>Example - News</title><source>News</source>
        <pubDate>Wed, 28 May 2025 21:00:00 GMT</pubDate></item><item/></channel></rss>"""
        first, second = parse_feed(xml, "Odisha")
        self.assertEqual(first[1:3], ["Example", "2025-05-29"])
        self.assertEqual(second[2], "")


if __name__ == "__main__":
    unittest.main()
