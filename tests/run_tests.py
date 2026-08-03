"""
Zero-dependency test runner (uses only the standard library `unittest`).

Use this if pytest isn't installed in your environment:
    python3 tests/run_tests.py

If you do have pytest available, `pytest tests/test_detectors.py -v` runs
the same 15 cases with nicer output.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from detectors import run_all_detectors, resolve_overlaps  # noqa: E402


class TestCases(unittest.TestCase):
    def _cats(self, text):
        findings = resolve_overlaps(run_all_detectors(text))
        return {f.category for f in findings}, findings

    def test_01_email_and_name(self):
        cats, _ = self._cats("Please reach out to our client, Contact: Jane Doe, at "
                              "jane.doe@example.com about the invoice.")
        self.assertIn("contact", cats)

    def test_02_phone_number(self):
        cats, _ = self._cats("You can reach the volunteer coordinator at (555) 234-9871 anytime this week.")
        self.assertIn("contact", cats)

    def test_03_ssn(self):
        cats, _ = self._cats("For the background check form, his SSN is 123-45-6789.")
        self.assertIn("gov_financial", cats)

    def test_04_credit_card(self):
        cats, _ = self._cats("Please charge the deposit to card number 4111 1111 1111 1111 for the retreat.")
        self.assertIn("gov_financial", cats)

    def test_05_api_key(self):
        cats, _ = self._cats("Here is the AWS key so you can debug it: AKIAABCDEFGHIJKLMNOP, "
                              "don't commit it though.")
        self.assertIn("credentials", cats)

    def test_06_password(self):
        cats, _ = self._cats("The HR portal login is jsmith and password: Summer2024! "
                              "-- please rotate it soon.")
        self.assertIn("credentials", cats)

    def test_07_medical(self):
        cats, _ = self._cats("Our client was diagnosed with major depressive disorder last spring "
                              "and started therapy.")
        self.assertIn("medical", cats)

    def test_08_employee_id(self):
        cats, _ = self._cats("Please update the file for Employee ID: E-48213 with his new department.")
        self.assertIn("employee_client", cats)

    def test_09_volunteer_id(self):
        cats, _ = self._cats("Volunteer ID V-1092 completed the background check on Monday.")
        self.assertIn("employee_client", cats)

    def test_10_confidential_project(self):
        cats, _ = self._cats("This is confidential, do not share outside the team: Project Falcon's "
                              "internal budget is $2.3M and launches next quarter.")
        self.assertIn("confidential", cats)

    def test_11_layered_case_multiple_categories(self):
        cats, _ = self._cats(
            "Hi, can you help me draft an email to john.smith@acme.com about employee E-77123? "
            "He was diagnosed with hypertension and his account number: 88213456701 needs updating. "
            "Also here's the api_key: sk_live_51H8xJ2KcQ9zRtUvWx for the integration."
        )
        self.assertTrue(
            {"contact", "employee_client", "medical", "gov_financial", "credentials"}.issubset(cats)
        )

    def test_12_safe_meeting_time(self):
        cats, findings = self._cats("The project meeting is scheduled for 3:00 PM.")
        self.assertEqual(cats, set(), f"Over-redacted: {findings}")

    def test_13_safe_generic_question(self):
        cats, findings = self._cats("Can you help me summarize this article about renewable energy "
                                     "trends for a blog post?")
        self.assertEqual(cats, set(), f"Over-redacted: {findings}")

    def test_14_safe_business_metric(self):
        cats, findings = self._cats("Our team velocity increased by 12% last sprint compared to the one before.")
        self.assertEqual(cats, set(), f"Over-redacted: {findings}")

    def test_15_safe_capitalized_words_not_flagged_as_name(self):
        cats, findings = self._cats("New York is a great city to visit in the fall, especially "
                                     "around Central Park.")
        self.assertEqual(cats, set(), f"Over-redacted: {findings}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
