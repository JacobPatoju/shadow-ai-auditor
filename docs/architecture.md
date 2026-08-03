# Architecture & Detection Design

## System overview

```
┌─────────────────────────────────────────────────────────┐
│                    Browser (user's session)               │
│                                                             │
│   ┌───────────────┐   text    ┌─────────────────────┐     │
│   │  Streamlit UI  │──────────▶│  Detection Engine    │     │
│   │  (src/app.py)  │           │  (src/detectors.py)  │     │
│   │                │◀──────────│                      │     │
│   │                │ findings  └─────────────────────┘     │
│   │                │                                        │
│   │                │   findings +    ┌────────────────┐    │
│   │                │──user choices──▶│  Redactor      │    │
│   │                │◀── safe text ───│ (src/redactor)  │    │
│   └───────────────┘                  └────────────────┘    │
│                                                             │
│   No network calls. No disk writes. No database.           │
└─────────────────────────────────────────────────────────┘
```

Everything happens inside the Streamlit server process for that session. There is no
backend API, no database, and no outbound network call made with the user's text. This
is intentional: a tool whose entire purpose is "don't leak this text to a third party"
should not itself be a third party the text gets sent to.

## Detection design

### Two kinds of rules, on purpose

1. **Structural rules** — the shape of the data itself is the signal. Emails, phone
   numbers, SSNs, AWS/GitHub/Slack tokens, PEM private key blocks. Where a real validation
   exists, we use it: credit card numbers are checked against the **Luhn algorithm**, not
   just "16 digits in a row," which is a common false-positive source for naive detectors.

2. **Context-triggered rules** — the data only becomes sensitive in combination with a
   nearby keyword. A name is only flagged when introduced by "name:", "contact:",
   "patient:", "client:", "employee:", "volunteer:", or "my name is" — never from bare
   capitalization. A number is only an "Employee ID" when the word "employee" precedes it.
   A clause is only flagged as medical when it follows "diagnosed with," "prescribed," etc.
   A sentence is only flagged as confidential when it contains an explicit signal word
   ("confidential," "do not distribute," "trade secret," "NDA," ...).

This split exists specifically to satisfy the brief's anti-over-redaction requirement.
The example given in the brief — "The project meeting is scheduled for 3:00 PM." — has no
structural pattern (no valid SSN/card/phone shape) and no context keyword, so it survives
untouched. This is tested directly in `tests/test_detectors.py`.

### The six categories

| Category | Examples matched | Severity |
|---|---|---|
| Names & Contact Info | email, phone, context-triggered full name, street address | low–medium |
| Government / Financial ID | SSN, Luhn-valid card number, passport #, bank/routing #, EIN | high |
| Passwords / API Keys / Credentials | AWS/GitHub/Slack tokens, PEM private keys, `password:`/`api_key:` assignments | high |
| Medical / Sensitive Personal Info | "diagnosed with X," HIV/AIDS/psychiatric terms, medical record #/patient ID | high |
| Employee / Client / Volunteer Info | employee/volunteer/client ID, salary figures | medium |
| Confidential Org / Project Info | sentence containing "confidential," "trade secret," "NDA," "unreleased," etc. | medium |

Full explanation strings shown to the user (why each category is risky) live next to each
rule in `src/detectors.py`.

### Overlap resolution

Two rules can legitimately match overlapping spans (e.g. a "client:" name trigger near a
medical clause). `resolve_overlaps()` sorts findings by start position, then by longest
match, then by highest severity, and keeps the first non-overlapping candidate at each
position — so the UI never shows double-highlighted or contradictory spans.

### Redaction

`apply_redactions()` in `src/redactor.py` is a pure function: given the original text, the
full finding list, and the set of finding indices the user left checked, it splices in
placeholders (`[EMAIL]`, `[SSN]`, `[EMPLOYEE ID]`, etc.) back-to-front so earlier offsets
stay valid. Unchecking a finding in the UI (the undo/keep control) simply removes its index
from that set — the original text for that span is left untouched.

## Known limitations

- Name detection requires an explicit context cue by design; a name mentioned with zero
  surrounding context (e.g. a name dropped mid-sentence with no "contact:"/"patient:" style
  cue) will not be caught. This is a deliberate precision-over-recall tradeoff to avoid
  over-redacting common capitalized phrases.
- Regex-based confidential-info detection depends on an explicit signal word/phrase being
  present; a confidential fact stated with no such signal (implicit confidentiality) won't
  be flagged.
- English-only; no multilingual support (listed as a Tier 2 stretch goal we didn't attempt).
- No OCR/file upload — text must be pasted directly, per the Tier 1 requirement.

See `docs/reflection.md` for the fuller discussion of tradeoffs and what we'd improve next.
