import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from parallax.engine import replay, body_diff, business_violations
from parallax.fixtures import load_fixtures
from parallax.web import app
from parallax.market import build_market

class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.fixtures = load_fixtures()

    def test_fixed_pass(self):
        report = replay(self.fixtures, "fixed")
        self.assertEqual((report["gate"], report["passed"]), ("PASS", 6))
        self.assertTrue(all(not r["diffs"] for r in report["results"]))

    def test_stock_bug_exact_failures(self):
        report = replay(self.fixtures, "stock-bug")
        self.assertEqual(report["gate"], "BLOCK")
        self.assertEqual({x["id"] for x in report["results"] if not x["passed"]}, {"stock-01", "budget-02"})
        r = report["results"][0]
        self.assertEqual(r["baseline"]["status"], 200)
        self.assertEqual(r["candidate"]["status"], 200)
        self.assertEqual(r["baseline"]["body"]["seller_id"], "B")
        self.assertEqual(r["candidate"]["body"]["seller_id"], "C")
        self.assertTrue(any("out of stock" in f["detail"] for f in r["findings"]))

    def test_budget_bug(self):
        report = replay(self.fixtures, "budget-bug")
        self.assertEqual({x["id"] for x in report["results"] if not x["passed"]}, {"budget-02"})

    def test_schema_bug(self):
        report = replay(self.fixtures, "schema-bug")
        self.assertEqual(report["failed"], 6)
        self.assertTrue(all(any(f["type"] == "schema" for f in r["findings"]) for r in report["results"]))

    def test_outage(self):
        report = replay(self.fixtures, "error")
        self.assertEqual(report["failed"], 6)
        self.assertTrue(all(r["candidate"]["status"] == 503 for r in report["results"]))

    def test_trace_ignored(self):
        self.assertEqual(body_diff({"trace_id":"x","seller_id":"A"}, {"trace_id":"y","seller_id":"A"}), [])
        self.assertEqual(body_diff({"x":{"trace_id":1}}, {"x":{"trace_id":2}})[0]["path"], "/x/trace_id")

    def test_diff_nested_array_and_null(self):
        self.assertEqual(body_diff({"items":[1,2]}, {"items":[1,3]})[0]["path"], "/items/1")
        self.assertEqual(body_diff({"x":None}, {})[0]["kind"], "removed")
        self.assertEqual(body_diff({"x":True}, {"x":1})[0]["kind"], "changed")

    def test_bad_quote_is_detected(self):
        request=self.fixtures[0]["request"]
        self.assertTrue(business_violations(request, {"seller_id":"B","price":1,"days":1}))

    def test_fixture_validation(self):
        with tempfile.TemporaryDirectory() as dir:
            path=Path(dir)/"bad.json"
            path.write_text(json.dumps([self.fixtures[0],self.fixtures[0]]))
            with self.assertRaises(ValueError): load_fixtures(path)

    def test_endpoint_validation(self):
        with TestClient(build_market("fixed")) as c:
            self.assertEqual(c.post("/quote", json={"budget":-1,"sellers":[]}).status_code,422)

    def test_api(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/").status_code,200)
            self.assertEqual(len(c.get("/api/fixtures").json()),6)
            self.assertEqual(c.post("/api/replay",json={"candidate":"fixed"}).json()["gate"],"PASS")
            self.assertEqual(c.post("/api/replay",json={"candidate":"http://outside.example"}).status_code,422)
            custom=[self.fixtures[0]]
            result=c.post("/api/replay",json={"candidate":"stock-bug","fixtures":custom}).json()
            self.assertEqual((result["total"],result["failed"]),(1,1))
            self.assertEqual(c.post("/api/replay",json={"candidate":"fixed","fixtures":[]}).status_code,422)
            self.assertEqual(c.post("/api/replay",json={"candidate":"fixed","fixtures":[{"id":"bad"}]}).status_code,422)

if __name__=="__main__": unittest.main()
