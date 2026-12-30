"""Test suite for wedding-forge: engine, API and the frontend contract."""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from engine import exports, samples  # noqa: E402
from engine.brief import parse_brief  # noqa: E402
from engine.review import review_brief  # noqa: E402
from engine.score import PROFILES  # noqa: E402

TODAY = "2026-12-29"


def brief_text(extra=""):
    return (
        "[Event]\n"
        "date: 2027-05-14\n"
        "venue: Riverside Barn\n"
        "city: St Louis\n"
        "capacity: 120\n"
        "ceremony time: 4:00 PM\n"
        "reception start: 6:00 PM\n"
        "reception end: 11:00 PM\n"
        "seats per table: 10\n"
        "budget total: 28000\n"
        "\n"
        "[Budget]\n"
        "venue: 9000\n"
        "catering: 7200\n"
        "florals: 1800\n"
        "contingency: 2000\n"
        "\n"
        "[Catering]\n"
        "per_person: 85\n"
        "service_charge: 0.20\n"
        "gratuity: 0.18\n"
        "tax: 0.0875\n"
        "\n"
        "[Guests]\n"
        "Name | Side | Group | Type | RSVP | Meal | Notes\n"
        "Rosa Alvarez | groom | Alvarez | adult | attending |  | wheelchair\n"
        "Miguel Alvarez | groom | Alvarez | adult | attending |  | \n"
        "Sofia Alvarez | both | Alvarez | child | attending |  | \n"
        "Linh Nguyen | bride | Nguyen | adult | attending |  | \n"
        "Hannah Vogel | both | Vogel | adult | declined |  | \n"
        "Omar Haddad | groom | college | adult | undecided |  | plus one\n"
        "\n"
        "[Vendors]\n"
        "Name | Category | Status | Deposit | Notes\n"
        "Riverside Barn | venue | contracted | 4500 | balance due 2027-03-01\n"
        "Blue Vines Catering | catering | inquiry | 0 | \n"
        "\n"
        "[Seating]\n"
        "table_size: 10\n"
        "keep_apart: Rosa Alvarez, Linh Nguyen\n"
        + extra
    )


class BriefParserTests(unittest.TestCase):
    def test_event_fields(self):
        brief = parse_brief(brief_text())
        self.assertEqual(brief.event["venue"], "Riverside Barn")
        self.assertEqual(brief.event["date"], "2027-05-14")
        self.assertEqual(brief.event["capacity"], 120)
        self.assertEqual(brief.event["seats_per_table"], 10)

    def test_budget_lines(self):
        brief = parse_brief(brief_text())
        self.assertEqual(brief.budget["total"], 28000)
        self.assertEqual(brief.budget["venue"], 9000)
        self.assertEqual(brief.budget["contingency"], 2000)

    def test_guest_rows(self):
        brief = parse_brief(brief_text())
        names = sorted(g.name for g in brief.guests)
        self.assertIn("Rosa Alvarez", names)
        self.assertIn("Sofia Alvarez", names)
        rosa = [g for g in brief.guests if g.name == "Rosa Alvarez"][0]
        self.assertEqual(rosa.side, "groom")
        self.assertEqual(rosa.group, "Alvarez")
        self.assertIn("wheelchair", rosa.needs)

    def test_plus_one_and_status(self):
        brief = parse_brief(brief_text())
        omar = [g for g in brief.guests if g.name == "Omar Haddad"][0]
        self.assertTrue(omar.plus_one)
        self.assertEqual(omar.status, "undecided")
        hannah = [g for g in brief.guests if g.name == "Hannah Vogel"][0]
        self.assertEqual(hannah.status, "declined")

    def test_vendor_rows(self):
        brief = parse_brief(brief_text())
        names = sorted(v.name for v in brief.vendors)
        self.assertIn("Riverside Barn", names)
        self.assertIn("Blue Vines Catering", names)
        barn = [v for v in brief.vendors if v.name == "Riverside Barn"][0]
        self.assertEqual(barn.status, "booked")
        self.assertEqual(barn.deposit, 4500)

    def test_empty_brief_parses(self):
        brief = parse_brief("")
        self.assertEqual(brief.guests, [])
        self.assertEqual(brief.vendors, [])

    def test_unknown_budget_category_warns(self):
        brief = parse_brief("[Budget]\nwatermelon: 100\n")
        self.assertTrue(any("watermelon" in w for w in brief.warnings))


class ComputeTests(unittest.TestCase):
    def setUp(self):
        self.report = review_brief(brief_text(), today=None, profile="general")

    def test_headcount(self):
        hc = self.report["headcount"]
        self.assertEqual(hc["invited_named"], 6)
        self.assertEqual(hc["plus_ones"], 1)
        self.assertEqual(hc["invited_total"], 7)
        self.assertEqual(hc["declined"], 1)
        self.assertEqual(hc["children"], 1)
        self.assertGreaterEqual(hc["tables_needed"], 1)

    def test_catering_math(self):
        cat = self.report["catering"]
        self.assertTrue(cat["priced"])
        meals = self.report["headcount"]["meals"]
        expected = meals * cat["per_person"]
        self.assertAlmostEqual(cat["food"], expected, places=2)
        self.assertGreater(cat["total"], cat["food"])
        self.assertAlmostEqual(cat["per_guest"], cat["total"] / self.report["headcount"]["expected"], places=2)

    def test_budget_totals(self):
        budget = self.report["budget"]
        self.assertTrue(budget["has_total"])
        self.assertEqual(budget["total_budget"], 28000)
        self.assertEqual(budget["planned"], 9000 + 7200 + 1800 + 2000)
        self.assertAlmostEqual(budget["variance"], budget["planned"] - budget["total_budget"], places=2)
        self.assertLess(budget["variance"], 0)
        self.assertFalse(budget["over_budget"])
        self.assertGreater(budget["cost_per_guest"], 0)

    def test_timeline_has_a_date(self):
        tl = self.report["timeline"]
        self.assertEqual(tl["wedding_date"], "2027-05-14")
        self.assertIsNotNone(tl["days_to_wedding"])
        self.assertGreater(tl["days_to_wedding"], 0)

    def test_run_of_show(self):
        ros = self.report["run_of_show"]
        self.assertTrue(ros["has_times"])
        self.assertTrue(ros["entries"])
        self.assertEqual(ros["ceremony"], "16:00")

    def test_seating_places_guests(self):
        seat = self.report["seating"]
        self.assertGreater(seat["table_count"], 0)
        self.assertEqual(seat["unplaced_count"], 0)
        seated = sum(len(t["members"]) for t in seat["tables"])
        self.assertGreater(seated, 0)

    def test_keep_apart_conflict_is_reported(self):
        report = review_brief(brief_text(), today=None, profile="general")
        conflicts = report["seating"]["conflicts"]
        self.assertTrue(conflicts)
        self.assertTrue(any(c["type"] == "keep_apart" for c in conflicts))


class RulesAndScoreTests(unittest.TestCase):
    def test_missing_budget_is_flagged(self):
        report = review_brief("[Event]\nvenue: Somewhere\n", today=None)
        ids = [f["id"] for f in report["findings"]]
        self.assertIn("budget-no-total", ids)
        self.assertIn("guests-none", ids)

    def test_missing_date_caps_the_review(self):
        report = review_brief("[Budget]\ntotal: 10000\n", today=None)
        cap_ids = [c["id"] for c in report["score"]["caps"]]
        self.assertIn("no-date", cap_ids)
        self.assertLessEqual(report["score"]["overall"], 50)

    def test_every_finding_has_evidence_and_a_fix(self):
        report = review_brief(brief_text(), today=None)
        self.assertTrue(report["findings"])
        for finding in report["findings"]:
            self.assertTrue(finding["evidence"].strip())
            self.assertTrue(finding["fix"].strip())
            self.assertIn(finding["severity"], ("critical", "high", "medium", "low", "note"))

    def test_five_axes_and_weights_sum_to_100(self):
        report = review_brief(brief_text(), today=None)
        axes = report["score"]["axes"]
        self.assertEqual(len(axes), 5)
        self.assertEqual(sum(a["weight"] for a in axes.values()), 100)

    def test_profiles_change_the_score(self):
        general = review_brief(brief_text(), today=None, profile="general")
        budget = review_brief(brief_text(), today=None, profile="budget_audit")
        self.assertNotEqual(general["score"]["weights"], budget["score"]["weights"])
        self.assertEqual(budget["score"]["weights"]["budget"], 40)

    def test_fix_plan_projects_a_higher_score(self):
        report = review_brief(brief_text(), today=None)
        plan = report["score"]["fix_plan"]
        self.assertTrue(plan)
        self.assertGreaterEqual(report["score"]["projected_after_fixes"], report["score"]["overall"])

    def test_over_budget_is_detected(self):
        text = brief_text().replace("venue: 9000", "venue: 40000")
        report = review_brief(text, today=None)
        self.assertTrue(report["budget"]["over_budget"])
        ids = [f["id"] for f in report["findings"]]
        self.assertIn("budget-over", ids)


class SampleTests(unittest.TestCase):
    def test_every_sample_reviews(self):
        for name in samples.sample_names():
            report = review_brief(samples.get_sample(name))
            self.assertIn("score", report)
            self.assertGreaterEqual(report["score"]["overall"], 0)
            self.assertLessEqual(report["score"]["overall"], 100)
            self.assertTrue(report["headcount"]["invited_total"] >= 0)

    def test_control_sample_is_clean(self):
        report = review_brief(samples.get_sample("garden_wedding"))
        self.assertGreaterEqual(report["score"]["overall"], 90)
        self.assertEqual(report["score"]["counts"]["critical"], 0)

    def test_tight_timeline_is_flagged(self):
        report = review_brief(samples.get_sample("tight_timeline"))
        self.assertLess(report["score"]["overall"], 60)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.report = review_brief(brief_text(), today=None)

    def test_markdown(self):
        name, mime, body = exports.export(self.report, "md")
        self.assertEqual(name, "report.md")
        self.assertIn("text/markdown", mime)
        self.assertIn("# Wedding plan review", body)
        self.assertIn("## Fix plan", body)

    def test_json(self):
        name, mime, body = exports.export(self.report, "json")
        parsed = json.loads(body)
        self.assertEqual(parsed["score"]["overall"], self.report["score"]["overall"])

    def test_csvs(self):
        for fmt, header in (
            ("csv", "id,severity,axis,title,evidence,why,fix"),
            ("budget-csv", "category,label,amount,share_pct,usual_low_pct,usual_high_pct"),
            ("timeline-csv", "task,due,status,days_until,why"),
            ("seating-csv", "table,name,side,group,kind,meal,rsvp,plus_one,needs"),
            ("plan-csv", "step,title,axis,severity,gain,projected,blocked_by,fix"),
        ):
            name, mime, body = exports.export(self.report, fmt)
            self.assertTrue(body.startswith(header), fmt)
            self.assertIn("text/csv", mime)

    def test_ics(self):
        name, mime, body = exports.export(self.report, "ics")
        self.assertIn("text/calendar", mime)
        self.assertTrue(body.startswith("BEGIN:VCALENDAR"))
        self.assertIn("BEGIN:VEVENT", body)
        self.assertTrue(body.rstrip().endswith("END:VCALENDAR"))

    def test_unknown_format(self):
        with self.assertRaises(KeyError):
            exports.export(self.report, "pdf")


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="wedding-forge-test-")
        os.environ["WEDDING_FORGE_DB"] = os.path.join(cls.tmp, "test.db")
        import app as app_module
        app_module.app.config["TESTING"] = True
        cls.client = app_module.app.test_client()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_samples_list_and_detail(self):
        response = self.client.get("/api/samples")
        payload = response.get_json()
        self.assertTrue(payload["samples"])
        name = payload["samples"][0]["name"]
        detail = self.client.get("/api/samples/" + name).get_json()
        self.assertEqual(detail["name"], name)
        self.assertTrue(detail["brief"].strip())
        self.assertEqual(self.client.get("/api/samples/nope").status_code, 404)

    def test_review(self):
        response = self.client.post("/api/review", json={"brief": brief_text(), "profile": "general"})
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertIn("findings", payload)
        self.assertIn("axes", payload["score"])
        self.assertEqual(self.client.post("/api/review", json={"brief": "  "}).status_code, 400)

    def test_save_and_list_runs(self):
        report = self.client.post("/api/review", json={"brief": brief_text()}).get_json()
        saved = self.client.post("/api/save", json={
            "brief": brief_text(), "report": report, "rating": 4, "notes": "good plan"
        }).get_json()
        self.assertTrue(saved["saved"])
        runs = self.client.get("/api/runs").get_json()["runs"]
        self.assertTrue(runs)
        detail = self.client.get("/api/runs/%d" % saved["id"]).get_json()
        self.assertEqual(detail["rating"], 4)
        rated = self.client.post("/api/runs/%d/rating" % saved["id"], json={"rating": 5}).get_json()
        self.assertEqual(rated["rating"], 5)
        self.assertEqual(self.client.post("/api/runs/%d/rating" % saved["id"], json={"rating": 9}).status_code, 400)
        self.assertEqual(self.client.get("/api/runs/99999").status_code, 404)

    def test_exports(self):
        report = self.client.post("/api/review", json={"brief": brief_text()}).get_json()
        response = self.client.post("/api/export/md", json={"report": report})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Wedding plan review", response.get_data(as_text=True))
        self.assertEqual(self.client.post("/api/export/pdf", json={"report": report}).status_code, 404)
        self.assertEqual(self.client.post("/api/export/md", json={}).status_code, 400)

    def test_index_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("wedding-forge", body)
        self.assertIn("budget_audit", body)


class FrontendContractTests(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(BASE_DIR, "static", "app.js"), encoding="utf-8") as handle:
            self.js = handle.read()
        with open(os.path.join(BASE_DIR, "templates", "index.html"), encoding="utf-8") as handle:
            self.html = handle.read()

    def test_element_ids_used_by_js_exist_in_the_template(self):
        ids = set(re.findall(r'\$\("([^"]+)"\)', self.js))
        self.assertTrue(ids)
        for element_id in sorted(ids):
            self.assertIn('id="' + element_id + '"', self.html, element_id)

    def test_js_calls_only_routes_the_api_defines(self):
        with open(os.path.join(BASE_DIR, "app.py"), encoding="utf-8") as handle:
            api = handle.read()
        routes = set(re.findall(r'@app\.route\("([^"]+)"', api))
        prefixes = set()
        for known in routes:
            prefixes.add(known.split("<")[0].rstrip("/"))
        called = set(re.findall(r'fetch\("(/api/[^"]*)"', self.js))
        self.assertTrue(called)
        for route in sorted(called):
            base = route.rstrip("/")
            matched = False
            for prefix in prefixes:
                if base == prefix or base.startswith(prefix + "/"):
                    matched = True
                    break
            self.assertTrue(matched, route)

    def test_template_has_the_core_controls(self):
        for needle in ('id="brief"', 'id="profile"', 'id="review-btn"',
                       'id="sample-select"', 'id="save-btn"', 'id="report"'):
            self.assertIn(needle, self.html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
