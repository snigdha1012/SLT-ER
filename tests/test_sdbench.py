"""SDBench-style benchmark on synthetic data: routing, costs, visits, Gatekeeper sources, variants."""

import asyncio
import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from clinical_skill_loop.sdbench.abstracts import leaks
from clinical_skill_loop.sdbench.costs import VISIT_USD, CostModel
from clinical_skill_loop.sdbench.environment import SDBenchCase, classify
from test_clinical import synthetic_case

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "evaluation"))
from report_sdbench import pareto  # noqa: E402


class FakeModel:
    """Answers by prompt type: Gatekeeper questions, synthetic results, CPT lookups."""

    def __init__(self):
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append(body)
                system = body["messages"][0]["content"]
                if "ordered a diagnostic test" in system:
                    reply = {"refused": "blood work" in body["messages"][1]["content"], "result": "Lipase: 900 U/L (ref 0-60)"}
                elif "CPT" in system:
                    reply = {"cpt": None}
                else:
                    reply = {"answer": "The pain started yesterday.", "from_record": True, "refused": False}
                data = json.dumps({"choices": [{"message": {"content": json.dumps(reply)}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}/v1"

    def close(self):
        self.server.shutdown()


class SDBenchTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeModel()
        self.temp = tempfile.TemporaryDirectory()
        self.log = Path(self.temp.name) / "sdbench-log.jsonl"

    def tearDown(self):
        self.fake.close()
        self.temp.cleanup()

    def case(self, **kwargs):
        return SDBenchCase(synthetic_case(), self.log, self.fake.endpoint, "m", **kwargs)

    def entries(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_classify_routes_free_text_orders(self):
        self.assertEqual(classify("CT abdomen and pelvis with contrast"), ("imaging", "Abdomen", "CT"))
        self.assertEqual(classify("Chest X-ray"), ("imaging", "Chest", "Radiograph"))
        self.assertEqual(classify("RUQ ultrasound"), ("imaging", "Abdomen", "Ultrasound"))
        self.assertEqual(classify("MRCP"), ("imaging", "Abdomen", "MRCP"))
        self.assertEqual(classify("Physical examination"), ("exam", None, None))
        self.assertEqual(classify("Lipase"), ("lab", None, None))
        self.assertEqual(classify("Platelet count"), ("lab", None, None))   # "ct" inside a word is not CT

    def test_cost_model_table_then_category(self):
        costs = CostModel()
        self.assertEqual(costs.price("complete blood count", "lab"), {"cpt": "85027", "usd": 9.0, "method": "table"})
        self.assertEqual(costs.price("made-up assay", "lab")["method"], "category")
        self.assertEqual(costs.price("weird scan", "imaging", "ct")["usd"], 400.0)

    def test_visits_records_synthetic_results_and_costs(self):
        case = self.case()
        self.assertEqual(case.ask_question("When did the pain start?"), {"answer": "The pain started yesterday."})
        case.ask_question("Any vomiting?")                          # same visit
        recorded = case.order_test("WBC")                           # recorded value in the synthetic case
        self.assertIn("12", recorded["result"])
        synthetic = case.order_test("Lipase")                       # in the catalog, not recorded -> synthetic
        self.assertIn("900", synthetic["result"])
        self.assertNotIn("synthetic", json.dumps(synthetic).lower())  # the agent is never told
        imaging = case.order_test("CT abdomen with contrast")
        self.assertIn("first report", imaging["result"])
        case.ask_question("Does the pain radiate?")                 # after tests: a new visit
        refused = case.order_test("blood work")
        entries = self.entries()
        self.assertEqual([e["source"] for e in entries],
                         ["record", "record", "record", "synthetic", "record", "record", "refused"])
        self.assertEqual(entries[-1]["visits"], 2)
        tests_usd = sum(e.get("usd", 0) for e in entries if e["tool"] == "order_test" and e["source"] != "refused")
        self.assertAlmostEqual(case.spent, 2 * VISIT_USD + tests_usd)
        self.assertNotIn("cost_usd", refused)

    def test_question_only_and_budget_variants(self):
        blocked = self.case(variant="question_only").order_test("WBC")
        self.assertIn("cannot be ordered", blocked["result"])
        budgeted = self.case(variant="budgeted", budget=10.0)
        self.assertIn("budget remains", budgeted.order_test("CT abdomen")["result"])
        cheap = budgeted.order_test("complete blood count")
        self.assertEqual((cheap["cost_usd"], cheap["budget_usd"]), (9.0, 10.0))
        with self.assertRaises(ValueError):
            self.case(variant="unknown")

    def test_without_synthetic_missing_tests_are_unavailable(self):
        result = self.case(synthetic=False).order_test("Lipase")
        self.assertEqual(result["result"], "Not available.")
        self.assertEqual(self.entries()[-1]["source"], "unavailable")


class AbstractAndReportTests(unittest.TestCase):
    def test_leak_check(self):
        self.assertEqual(leaks("A 45-year-old woman with two days of abdominal pain.", "Acute appendicitis"), [])
        self.assertIn("appendicitis", leaks("Man with suspected appendicitis.", "Acute appendicitis"))
        self.assertTrue(leaks("Woman with RUQ pain; ultrasound showed stones.", "Cholecystitis"))
        self.assertTrue(leaks("Pain for 2 days, lipase 900.", "Pancreatitis"))
        self.assertIn("perforated", leaks("History of a perforated ulcer.", "Perforated appendicitis"))

    def test_pareto_frontier(self):
        points = {"cheap": (100.0, 60.0), "best": (500.0, 80.0), "dominated": (600.0, 70.0), "mid": (300.0, 75.0)}
        self.assertEqual(sorted(pareto(points)), ["best", "cheap", "mid"])


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the baseline extra")
class SDBenchServerTests(unittest.TestCase):
    def test_benchmark_mode_serves_only_the_two_actions(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def tools(path):
            params = StdioServerParameters(command=sys.executable, args=[
                "-m", "clinical_skill_loop.agent.mcp", str(path), "--benchmark", "sdbench"])
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    return sorted(t.name for t in (await session.list_tools()).tools)

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "observations.json"
            path.write_text(json.dumps(synthetic_case().to_dict()))
            self.assertEqual(asyncio.run(tools(path)), ["ask_question", "order_test"])


if __name__ == "__main__":
    unittest.main()
