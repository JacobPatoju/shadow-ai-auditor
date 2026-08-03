# Reflection

## What we built

A Shadow AI Privacy Auditor: paste text intended for a public AI tool, get every sensitive
span across all 6 required categories highlighted with a plain-language explanation of why
it's risky, review each finding individually (with an undo/keep toggle for false positives),
and generate a redacted version with one click to copy. Everything runs client-side in the
Streamlit session — no text is stored, logged, or sent to any third-party service.

## Key tradeoffs

**Precision over recall on names and confidential info.** We only flag a name when it's
introduced by an explicit cue ("name:", "contact:", "patient:", etc.) and only flag
confidential info when a real signal word/phrase is present ("confidential," "trade secret,"
"NDA," ...). The alternative — flagging any two capitalized words, or any sentence that
mentions a project — would catch more real leaks but would also over-redact constantly,
which the brief explicitly penalizes ("The project meeting is scheduled for 3:00 PM." must
survive unchanged). We chose to under-catch rather than over-redact, and documented that
tradeoff explicitly rather than papering over it.

**Regex over ML.** The brief allows either. We chose pattern matching because it's fully
explainable (every finding traces to one named rule you can point at), deterministic and
testable, and it keeps the "no data leaves the browser" privacy story intact — there's no
model call, local or remote, that the input text has to pass through.

**Six categories over four.** The brief requires four; a shallower tool covering only four
would have been faster to build but would materially undercut real-world usefulness and the
30%-weighted detection-accuracy score.

## How we used AI

Claude was used as a pair-programmer throughout the build: designing the detection rule set
(deciding which signals should be structural vs. context-triggered, and specifically
identifying and fixing the over-redaction failure modes described above), writing the
Streamlit UI, and generating and iterating on the fictional test cases. Every rule was then
run against the test suite and the actual regex logic was inspected and corrected by hand
where tests failed (for example, an early version of the name detector matched "was" as a
capitalized name because `re.IGNORECASE` was accidentally applied to the whole pattern
instead of just the trigger keyword — caught by the "New York" / "Central Park" safe test
case, not assumed correct). AI accelerated the first draft of the rule set and boilerplate;
the detection logic was verified against real test runs, not taken on faith.

## Known limitations

- Names, medical references, and confidential statements without an explicit context cue
  are not caught (see `docs/architecture.md` for the full rationale).
- Regex patterns are inherently a finite list; a sufficiently unusual phrasing of any
  category can slip through.
- English-only.
- No file upload, browser extension, or real-time monitoring of other apps — text must be
  pasted into the tool directly.
- Credit card detection currently only recognizes the common `XXXX-XXXX-XXXX-XXXX` /
  `XXXX XXXX XXXX XXXX` spacing; a card number typed with no separators at all is not
  currently matched.

## What we'd improve next

- Add a lightweight NER model as a second-opinion layer for names, gated behind the same
  "does this look risky" confidence check, to catch names with no context cue
  without reintroducing bare-capitalization false positives.
- Configurable custom rules (let a user add their own keyword/regex without editing code).
- A severity-weighted overall risk score for the whole paste, not just per-finding.
- Multilingual keyword lists for the context-triggered categories.
