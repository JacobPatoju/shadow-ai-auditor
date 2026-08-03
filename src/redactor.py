"""
Applies redactions to the original text based on a set of enabled findings.

Kept separate from detectors.py so the "review & redact" step is a pure,
independently-testable function: given the original text, the full finding
list, and which findings the user chose to keep enabled, produce the safe
output. This is also what powers the undo/keep-per-finding control in the
UI (Tier 2 stretch goal) -- unchecking a finding simply removes it from the
`enabled_indices` set instead of redacting it.
"""


def apply_redactions(text: str, findings: list, enabled_indices: set) -> str:
    """Return `text` with every finding whose index is in `enabled_indices`
    replaced by its placeholder. Findings not in the set are left untouched
    (this is how a user "undoes" a false positive)."""
    to_apply = sorted(
        (f for i, f in enumerate(findings) if i in enabled_indices),
        key=lambda f: f.start,
        reverse=True,  # replace back-to-front so earlier offsets stay valid
    )
    out = text
    for f in to_apply:
        out = out[: f.start] + f.placeholder + out[f.end :]
    return out
