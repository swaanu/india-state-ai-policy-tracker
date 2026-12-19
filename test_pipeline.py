import csv
import json
import unittest
from analysis import summary
from classification import PRIORITY, classify
from collect import new_items, parse_feed, target_states
from dedup import audit_reviewed, cluster_articles
from pipeline import ROOT, WEB, article_url, build, parse_date, read_csv, report_date, reviewed_reports, state_name


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.feed = read_csv("rss.csv")
        self.review = read_csv("review.csv")
        self.events = read_csv("events.csv")

    def test_aliases(self):
        for name in ["TN", "T.N.", "Tamil-Nadu", "tamil nadu"]:
            self.assertEqual(state_name(name), "Tamil Nadu")
        for name in ["Bihar", "bihar", "BR", "B.R.", "बिहार"]:
            self.assertEqual(state_name(name), "Bihar")
        self.assertEqual(state_name("U.P."), "Uttar Pradesh")
        self.assertEqual(state_name("Madhya-Pradesh"), "Madhya Pradesh")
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
        for group in sources.values():
            self.assertEqual(len(group), len({r["url"] for r in group}))

    def test_two_decisions_in_one_report(self):
        report = dict(self.review[0], state="TN", event_id="one|two", reported="2025-01-09")
        reports = reviewed_reports(self.feed, [report])
        events = [dict(self.events[0], event_id=k) for k in ("one", "two")]
        rows, sources = build(reports, events)
        self.assertEqual(len(rows), 2)
        self.assertEqual(sources["one"], sources["two"])
        self.assertIn("| Tamil Nadu | 1 | 2 | 2 |", summary(rows, sources, reports))

    def test_review_boundary(self):
        for changes in [{"reported": "2026-01-01"}, {"url": "https://news.google.com/rss/x"},
                        {"rss_id": "missing"}, {"event_id": ""}, {"exclude_reason": "duplicate"}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                reviewed_reports(self.feed, [dict(self.review[0], **changes)])

    def test_bihar_sources(self):
        reports = reviewed_reports(self.feed, self.review)
        rows, sources = build(reports, self.events)
        dates = {"bihar-bhashini": "2025-07-04", "bihar-krishi-radio": "2025-09-29",
                 "bihar-ai-mission": "2025-11-25"}
        for row in rows:
            key = row["event_id"]
            if key in dates:
                self.assertEqual((row["state"], row["date"]), ("Bihar", dates[key]))
                self.assertGreaterEqual(len(sources[key]), 2)
        self.assertTrue(set(dates).issubset(sources))

    def test_published_outputs(self):
        reports = reviewed_reports(self.feed, self.review)
        rows, sources = build(reports, self.events)
        self.assertEqual(read_csv("reports.csv"), reports)
        with (WEB / "state_ai.csv").open(encoding="utf-8-sig", newline="") as f:
            exported = list(csv.DictReader(f))
        self.assertEqual(exported, [{k: str(v) for k, v in r.items()} for r in rows])
        script = (WEB / "data.js").read_text(encoding="utf-8")
        payload = json.loads(script.removeprefix("const tracker = ").rstrip(";\n"))
        self.assertEqual(payload["rows"], rows)
        self.assertEqual(payload["sources"], sources)
        self.assertEqual(payload["notes"], {e["event_id"]: e["note"] for e in self.events})
        clusters, _ = cluster_articles(self.feed)
        eval_stats = audit_reviewed(reports)
        self.assertEqual(
            (ROOT / "ANALYSIS.md").read_text(encoding="utf-8"),
            summary(rows, sources, reports, feed=self.feed, clusters=clusters, dedup_stats=eval_stats),
        )
        self.assertIn("funnel", payload)
        self.assertEqual(payload["funnel"]["rss_leads"], len(self.feed))

    def test_category_priority(self):
        for i, category in enumerate(PRIORITY):
            matches = "|".join(reversed(PRIORITY[i:]))
            result = classify(dict(categories=matches, evidence="proposal", status=""))
            self.assertEqual(result["category"], category)

    def test_evidence_and_status(self):
        event = dict(categories="Deployment", evidence="proposal|pilot", status="Paused")
        self.assertEqual(classify(event), dict(category="Deployment", stage_id=4,
                                               stage="Pilot", status="Paused"))
        for code in ("", "launched", "expected", "planned_approval"):
            with self.assertRaises(ValueError):
                classify(dict(event, evidence=code))
        with self.assertRaises(ValueError):
            classify(dict(event, categories="Policy|Unclear"))

    def test_sample_decisions(self):
        rows, _ = build(read_csv("reports.csv"), self.events)
        indexed = {row["event_id"]: row for row in rows}
        for key, category, stage in [
            ("odisha-tools", "Oversight", "Approved"),
            ("agri-approval", "Policy", "Approved"),
            ("microsoft-mou", "MoU", "Initiated"),
            ("assam-lab", "Infrastructure", "Announced"),
            ("forest-pilot", "Deployment", "Pilot"),
            ("bihar-bhashini", "MoU", "Initiated"),
            ("bihar-krishi-radio", "Deployment", "Announced"),
            ("bihar-ai-mission", "Policy", "Approved"),
            ("crimeos-announcement", "Deployment", "Operational")
        ]:
            self.assertEqual((indexed[key]["category"], indexed[key]["stage"]), (category, stage))
        self.assertEqual(indexed["mumbai-cameras"]["status"], "Pause reported")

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

    def test_dedup_clustering_and_separation(self):
        sample = [
            {"rss_id": "A1", "state": "Maharashtra", "reported": "2025-04-02", "source": "Outlet A",
             "headline": "Maharashtra partners with Microsoft for three AI centres of excellence", "url": ""},
            {"rss_id": "A2", "state": "Maharashtra", "reported": "2025-04-02", "source": "Outlet B",
             "headline": "Microsoft signs MoU for three AI centres of excellence in Maharashtra", "url": ""},
            {"rss_id": "B1", "state": "Maharashtra", "reported": "2025-04-03", "source": "Outlet C",
             "headline": "Maharashtra approves crop insurance blockchain scheme for farmers", "url": ""},
        ]
        clusters, _ = cluster_articles(sample, threshold=0.32, window=5)
        self.assertEqual(sorted(len(c) for c in clusters), [1, 2])

    def test_dedup_rss_reduces_duplicates(self):
        clusters, pairs = cluster_articles(self.feed, threshold=0.32, review_floor=0.18, window=5)
        self.assertLess(len(clusters), len(self.feed))
        self.assertTrue(any(p[0] == "borderline" for p in pairs))

    def test_dedup_reviewed_precision(self):
        reports = reviewed_reports(self.feed, self.review)
        stats = audit_reviewed(reports, threshold=0.12, window=5)
        self.assertEqual(stats["fp"], 0)
        self.assertGreaterEqual(stats["recall"], 0.90)

    def test_date_precision(self):
        self.assertEqual(parse_date("22nd May, 2025"), ("2025-05-22", "exact"))
        self.assertEqual(parse_date("May 2025"), ("2025-05", "month"))
        self.assertEqual(parse_date("FY 2025-26"), ("FY2025-26", "fiscal_year"))
        self.assertEqual(parse_date(""), ("", "missing"))
        with self.assertRaises(ValueError):
            parse_date("31 Feb 2025")

    def test_all_india_and_delhi_guard(self):
        self.assertEqual(state_name("Karnataka"), "Karnataka")
        self.assertEqual(state_name("New Delhi", "Delhi government approves AI policy"), "Delhi")
        with self.assertRaises(ValueError):
            state_name("New Delhi", "MeitY launches IndiaAI Mission in New Delhi")

    def test_amp_url_cleanup(self):
        raw = "https://www.newindianexpress.com/amp/story/states/odisha/2025/Sep/15/test?utm_source=x#top"
        self.assertEqual(article_url(raw), "https://www.newindianexpress.com/states/odisha/2025/Sep/15/test")

    def test_funnel_table_in_summary(self):
        reports = reviewed_reports(self.feed, self.review)
        rows, sources = build(reports, self.events)
        clusters, _ = cluster_articles(self.feed)
        stats = audit_reviewed(reports)
        md = summary(rows, sources, reports, feed=self.feed, clusters=clusters, dedup_stats=stats)
        self.assertIn("## Pipeline funnel by state", md)
        self.assertIn(f"| **Total** | **{len(self.feed)}** | **{len(clusters)}** | **{len(reports)}** |", md)

    def test_collect_target_states(self):
        self.assertEqual(target_states(["BR", "बिहार"]), ["Bihar"])
        self.assertEqual(len(target_states([])), 7)


if __name__ == "__main__":
    unittest.main()
