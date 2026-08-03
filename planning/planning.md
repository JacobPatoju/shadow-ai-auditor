# Planning Document

## Problem, restated

People paste text into public AI tools (ChatGPT, Gemini, Copilot) without noticing it
contains sensitive information — a name and email, an SSN, a password, a diagnosis, an
internal budget number. We're building a **Shadow AI Privacy Auditor**: paste text in,
get sensitive spans highlighted with an explanation, review and toggle each finding, and
generate a redacted version that's safe to actually send.

## Scope decision: all 6 detection categories, not just 4

The brief requires 4 of 6. We're doing all 6 (names/contact, government/financial IDs,
credentials, medical, employee/client/volunteer, confidential org info) because partial
coverage undercuts the tool's actual usefulness — a privacy auditor that misses two whole
categories of leaks isn't trustworthy. This is the single biggest lever on the "accuracy of
detection" (30%) and "practical value" (15%) scoring criteria.

## Approach: pattern + context matching, not ML

We're using regex-based structural rules (validated where possible — e.g. Luhn-checked
credit card numbers) plus context-triggered rules (a keyword like "employee id:" or
"diagnosed with" must be present before we flag a name or a number). No training, no
external NLP libraries, no API calls.

**Why not just "match any two capitalized words" for names, or "any 9-digit number" for IDs?**
Because that's exactly the failure mode the brief warns against: over-redaction. "New York",
"Monday Morning", and "Central Park" are not names. The problem statement's own example
sentence — "The project meeting is scheduled for 3:00 PM" — must survive unredacted, and a
bare heuristic detector would very likely mangle it (the "3:00 PM" could get misread as an ID).
So every rule requires either a real structural signature or an explicit contextual cue.
See `docs/architecture.md` for the full design.

## Why client-side only, no backend

Streamlit runs everything inside the session process. No text is written to a database, log
file, or third-party API. This is a deliberate answer to "responsible privacy and security
design" (20% of the score): the tool that helps you avoid leaking data to a public AI
shouldn't itself become a new place your data leaks to.

## Tech stack

- Python + Streamlit (single-page app, `src/app.py`)
- Standard library only for detection logic (`re`, `dataclasses`) — zero external
  detection dependencies, so nothing to review for its own privacy risk
- Deployed to Streamlit Community Cloud (free, matches the README's suggested hosts)

## Build plan (in commit order)

1. Detection engine (`src/detectors.py`) — one function per category, `Finding` dataclass,
   overlap resolution so overlapping matches don't double-count
2. Redaction engine (`src/redactor.py`) — pure function, independently testable
3. Test suite (`tests/`) — 15 fictional cases (10 required), including 4 safe cases
   specifically designed to catch over-redaction, run before the UI is built so the engine
   is proven correct in isolation
4. Streamlit UI (`src/app.py`) — text input, highlighted preview with tooltips, per-finding
   keep/redact checkboxes (undo control), severity badges, one-click copy button
5. Docs — architecture, reflection, walkthrough script
6. Deploy + record walkthrough video

## Stretch goals attempted (Tier 2)

- Severity/risk scoring (high/medium/low per finding)
- One-click "copy safe text" button
- Undo/keep controls per finding (uncheck a false positive instead of accepting the redaction)

Deliberately **not** attempted given the timeline: browser extension, ML/NER-based detection,
multilingual support, real-time monitoring, configurable custom rules. Per the brief, "a
well-executed Tier 1 submission outweighs incomplete attempts at all tiers" — we prioritized
getting all 6 categories rock-solid over spreading effort across every stretch goal.

## Known risks / open questions going in

- Regex-based detection will always have edge cases (see `docs/reflection.md` for the final
  list of known limitations after testing)
- No real data is used anywhere in development or testing, per the brief's responsible-data-use
  requirement — all test cases in `tests/test_cases.md` are fictional
