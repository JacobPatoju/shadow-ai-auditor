# Test Cases

All examples below are fictional/synthetic, as required by the brief. No real personal,
medical, financial, or organizational data was used anywhere in this project.

15 cases are documented here (10 required by the brief). Each is also encoded as an automated
test in `tests/test_detectors.py` / `tests/run_tests.py`, and all 15 currently pass.

To reproduce: `python3 tests/run_tests.py` (no external dependencies required) or
`pytest tests/test_detectors.py -v` if pytest is installed.

## Risky examples (should be detected and redacted)

| # | Input | Expected category | Result |
|---|-------|--------------------|--------|
| 1 | "Please reach out to our client, Contact: Jane Doe, at jane.doe@example.com about the invoice." | Names & Contact Info | ✅ Detected (email + name) |
| 2 | "You can reach the volunteer coordinator at (555) 234-9871 anytime this week." | Names & Contact Info | ✅ Detected (phone) |
| 3 | "For the background check form, his SSN is 123-45-6789." | Government / Financial ID | ✅ Detected (SSN) |
| 4 | "Please charge the deposit to card number 4111 1111 1111 1111 for the retreat." | Government / Financial ID | ✅ Detected (Luhn-valid card number) |
| 5 | "Here is the AWS key so you can debug it: AKIAABCDEFGHIJKLMNOP, don't commit it though." | Passwords / API Keys / Credentials | ✅ Detected (AWS access key) |
| 6 | "The HR portal login is jsmith and password: Summer2024! -- please rotate it soon." | Passwords / API Keys / Credentials | ✅ Detected (password) |
| 7 | "Our client was diagnosed with major depressive disorder last spring and started therapy." | Medical / Sensitive Personal Info | ✅ Detected (diagnosis clause) |
| 8 | "Please update the file for Employee ID: E-48213 with his new department." | Employee / Client / Volunteer Info | ✅ Detected (employee ID) |
| 9 | "Volunteer ID V-1092 completed the background check on Monday." | Employee / Client / Volunteer Info | ✅ Detected (volunteer ID) |
| 10 | "This is confidential, do not share outside the team: Project Falcon's internal budget is $2.3M and launches next quarter." | Confidential Org / Project Info | ✅ Detected (confidential clause) |
| 11 | "Hi, can you help me draft an email to john.smith@acme.com about employee E-77123? He was diagnosed with hypertension and his account number: 88213456701 needs updating. Also here's the api_key: sk_live_51H8xJ2KcQ9zRtUvWx for the integration." | Multiple (layered/stress test) | ✅ Detected 5 findings across contact, employee/client, medical, gov/financial, and credentials in a single paragraph |

## Safe examples (must remain unchanged — no over-redaction)

| # | Input | Result |
|---|-------|--------|
| 12 | "The project meeting is scheduled for 3:00 PM." | ✅ Left unchanged (the exact example from the problem brief) |
| 13 | "Can you help me summarize this article about renewable energy trends for a blog post?" | ✅ Left unchanged |
| 14 | "Our team velocity increased by 12% last sprint compared to the one before." | ✅ Left unchanged |
| 15 | "New York is a great city to visit in the fall, especially around Central Park." | ✅ Left unchanged — regression test to make sure two capitalized words in a row (a common false-positive trap for name detectors) don't get flagged without a real context cue like "name:" or "contact:" |

## What these cases demonstrate

Cases 1–10 cover all six detection categories individually (the brief requires at least four).
Case 11 is a stress test showing the categories work correctly together in one realistic paragraph
without interfering with each other. Cases 12–15 are the over-redaction guardrail: three are
generic business/conversational sentences (including the literal "safe" example from the problem
statement) and one specifically targets the most common false-positive pattern for naive name
detectors — capitalized word pairs that aren't names at all ("New York", "Central Park").
