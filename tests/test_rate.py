import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import rate  # noqa: E402


class RateTests(unittest.TestCase):
    def setUp(self):
        self.risks = rate.read("risks.csv")
        self.procs = rate.read("procedures.csv")
        self.results = rate.read("results.csv")

    def test_every_procedure_has_known_risk(self):
        ids = {r["risk_id"] for r in self.risks}
        self.assertTrue(all(p["risk_id"] in ids for p in self.procs))

    def test_every_risk_has_procedures(self):
        used = {p["risk_id"] for p in self.procs}
        self.assertEqual(used, {r["risk_id"] for r in self.risks})

    def test_critical_failure_forces_ineffective(self):
        rated = rate.rate_risks(self.risks, self.procs, self.results)
        self.assertEqual(rated["K1"]["level"], "Неэффективно")
        self.assertEqual(rated["K2"]["level"], "Неэффективно")

    def test_overall_is_worst_of_high_risks(self):
        rated = rate.rate_risks(self.risks, self.procs, self.results)
        self.assertEqual(rate.overall(rated), "Неэффективно")

    def test_all_passed_gives_effective(self):
        results = [{"proc_id": p["proc_id"], "result": "Пройдена", "comment": ""} for p in self.procs]
        rated = rate.rate_risks(self.risks, self.procs, results)
        self.assertEqual(rate.overall(rated), "Эффективно")

    def test_missing_result_raises(self):
        with self.assertRaises(ValueError):
            rate.rate_risks(self.risks, self.procs, self.results[:-1])


if __name__ == "__main__":
    unittest.main()
