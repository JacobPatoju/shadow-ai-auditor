# Walkthrough Video

**Video link:** <!-- TODO: paste your unlisted YouTube / Loom / Drive link here before the deadline -->

## Recording script (3–5 minutes)

This covers every point the brief requires. Read it once, then record — don't read it
verbatim on camera, just hit each beat in your own words.

**1. What you built and why (30s)**
"This is a Shadow AI Privacy Auditor — it catches sensitive information in text before you
paste it into ChatGPT, Gemini, or Copilot. The problem is people paste real names, IDs,
credentials, and medical or confidential info into public AI tools without noticing."

**2. How detection works end to end (60–90s)**
- Open the app, show the empty text box.
- Explain: "It uses two kinds of rules. Structural rules recognize the *shape* of data —
  like a Social Security Number's `XXX-XX-XXXX` format, or a credit card number that
  actually passes the Luhn checksum, not just any 16 digits. Context rules only fire when a
  keyword is nearby — a name is only flagged if it's introduced by 'name:' or 'contact:',
  so we don't flag every capitalized phrase."
- Mention all 6 categories on screen (point at the legend): names/contact, government/
  financial IDs, credentials, medical, employee/client/volunteer, confidential org info.

**3. Risky example — detect, explain, redact (60s)**
- Paste something like: *"Hi, can you help me draft an email to john.smith@acme.com about
  employee E-77123? He was diagnosed with hypertension and his account number:
  88213456701 needs updating. Also here's the api_key: sk_live_51H8xJ2KcQ9zRtUvWx for the
  integration."* (this is `tests/test_cases.md` case #11)
- Click Scan. Point out each highlighted span and its category/severity/explanation.
- Uncheck one finding to show the undo/keep control, then re-check it.
- Click "Copy safe text" and show the redacted output.

**4. Safe example — no over-redaction (30s)**
- Paste the literal example from the problem brief: *"The project meeting is scheduled for
  3:00 PM."*
- Scan it, show the "No sensitive information detected" result.
- Say explicitly: "This is the over-redaction check the brief calls out — a naive detector
  would likely flag the time or the word 'project.' Ours doesn't, because there's no
  structural match and no context keyword."

**5. Categories and why each is risky (30s)**
Quick verbal list, one sentence each — pull straight from `docs/architecture.md`'s table if
you want exact wording.

**6. How you used AI and what value it added (30s)**
Be honest and specific — see `docs/reflection.md`, "How we used AI" section, for the exact
story (Claude helped design the rule set and catch a real over-redaction bug via testing,
not blind trust).

**7. Known limitations and what's next (30s)**
Pull 2–3 items from `docs/reflection.md`'s "Known limitations" and "What we'd improve next"
sections — e.g. names/medical/confidential info need an explicit context cue to be caught,
English-only, no browser extension yet.

## Before you hit record

- [ ] Deploy the app (see main `README.md` for Streamlit Cloud steps) and use the **live
      URL**, not localhost, so the recording matches what graders will click on
- [ ] Have `tests/test_cases.md` case #11 and the brief's safe example ready to paste
- [ ] Keep it under 5 minutes
