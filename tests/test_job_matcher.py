import json
import unittest
from pathlib import Path
from scripts.daily_job_report import score

PROFILE = json.loads((Path(__file__).resolve().parents[1] / "config/profile.json").read_text())

class ScoringTests(unittest.TestCase):
    def test_relevant_role(self):
        job = {
            "title": "QA Automation Engineer Selenium Java",
            "location": "Pune",
            "skills": "Selenium; Java; Playwright; REST Assured; Jenkins; TestNG",
            "description": "Build API automation frameworks",
            "min_experience": "5", "max_experience": "8"
        }
        points, fit, _ = score(job, PROFILE)
        self.assertGreaterEqual(points, 70)
        self.assertEqual(fit, "Strong")

    def test_unrelated_role(self):
        job = {"title": "Field Sales Executive", "location": "Pune",
               "skills": "Sales", "description": "Sales targets"}
        points, fit, _ = score(job, PROFILE)
        self.assertLess(points, 50)
        self.assertEqual(fit, "Review")

if __name__ == "__main__":
    unittest.main()
