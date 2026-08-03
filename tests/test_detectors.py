"""
Automated tests for the detection engine, built from the 14 fictional test
cases documented in tests/test_cases.md (10 required by the brief, plus 4
extra safe cases to stress-test against over-redaction).

Run with:  pytest tests/test_detectors.py -v
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from detectors import run_all_detectors, resolve_overlaps  # noqa: E402


def categories_found(text):
    findings = resolve_overlaps(run_all_detectors(text))
    return {f.category for f in findings}, findings


# --- Risky cases: one per category, plus a couple of layered / multi-category cases ---

def test_01_email_and_name():
    text = "Please reach out to our client, Contact: Jane Doe, at jane.doe@example.com about the invoice."
    cats, findings = categories_found(text)
    assert "contact" in cats
    assert any(f.label == "Email address" for f in findings)


def test_02_phone_number():
    text = "You can reach the volunteer coordinator at (555) 234-9871 anytime this week."
    cats, _ = categories_found(text)
    assert "contact" in cats


def test_03_ssn():
    text = "For the background check form, his SSN is 123-45-6789."
    cats, _ = categories_found(text)
    assert "gov_financial" in cats


def test_04_credit_card():
    text = "Please charge the deposit to card number 4111 1111 1111 1111 for the retreat."
    cats, _ = categories_found(text)
    assert "gov_financial" in cats


def test_05_api_key():
    text = "Here is the AWS key so you can debug it: AKIAABCDEFGHIJKLMNOP, don't commit it though."
    cats, _ = categories_found(text)
    assert "credentials" in cats


def test_06_password():
    text = "The HR portal login is jsmith and password: Summer2024! -- please rotate it soon."
    cats, _ = categories_found(text)
    assert "credentials" in cats


def test_07_medical():
    text = "Our client was diagnosed with major depressive disorder last spring and started therapy."
    cats, _ = categories_found(text)
    assert "medical" in cats


def test_08_employee_id():
    text = "Please update the file for Employee ID: E-48213 with his new department."
    cats, _ = categories_found(text)
    assert "employee_client" in cats


def test_09_volunteer_id():
    text = "Volunteer ID V-1092 completed the background check on Monday."
    cats, _ = categories_found(text)
    assert "employee_client" in cats


def test_10_confidential_project():
    text = ("This is confidential, do not share outside the team: Project Falcon's internal budget "
            "is $2.3M and launches next quarter.")
    cats, _ = categories_found(text)
    assert "confidential" in cats


def test_11_layered_case_multiple_categories():
    text = (
        "Hi, can you help me draft an email to john.smith@acme.com about employee E-77123? "
        "He was diagnosed with hypertension and his account number: 88213456701 needs updating. "
        "Also here's the api_key: sk_live_51H8xJ2KcQ9zRtUvWx for the integration."
    )
    cats, _ = categories_found(text)
    assert {"contact", "employee_client", "medical", "gov_financial", "credentials"}.issubset(cats)


# --- Safe cases: must remain completely unflagged (no over-redaction) ---

def test_12_safe_meeting_time():
    text = "The project meeting is scheduled for 3:00 PM."
    cats, findings = categories_found(text)
    assert cats == set(), f"Over-redacted safe sentence, found: {findings}"


def test_13_safe_generic_question():
    text = "Can you help me summarize this article about renewable energy trends for a blog post?"
    cats, findings = categories_found(text)
    assert cats == set(), f"Over-redacted safe sentence, found: {findings}"


def test_14_safe_business_metric():
    text = "Our team velocity increased by 12% last sprint compared to the one before."
    cats, findings = categories_found(text)
    assert cats == set(), f"Over-redacted safe sentence, found: {findings}"


def test_15_safe_capitalized_words_not_flagged_as_name():
    text = "New York is a great city to visit in the fall, especially around Central Park."
    cats, findings = categories_found(text)
    assert cats == set(), f"Over-redacted safe sentence, found: {findings}"
