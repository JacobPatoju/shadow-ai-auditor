"""
Detection engine for the Shadow AI Privacy Auditor.

Design principle: every rule is either (a) a *structural* pattern with real
validation (e.g. credit card numbers are Luhn-checked, not just "16 digits
in a row"), or (b) a *context-triggered* pattern that requires a strong
keyword nearby (e.g. "diagnosed with", "employee id:", "password:").

We deliberately avoid bare heuristics like "two capitalized words in a row"
for names, because that is the single biggest cause of over-redaction --
it would flag "New York", "Monday Morning", "Best Regards", etc. Instead,
names are only flagged when introduced by an explicit context cue
(name:, contact:, patient:, client:, employee:, volunteer:, "my name is").

Each detector returns a list of Finding objects with offsets into the
ORIGINAL input text, so the UI can highlight in place and redaction can
splice the text back together safely.
"""

from dataclasses import dataclass
import re

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    start: int
    end: int
    text: str
    category: str      # key into CATEGORIES
    label: str          # short human label, e.g. "Phone number"
    severity: str        # "high" | "medium" | "low"
    explanation: str
    placeholder: str

CATEGORIES = {
    "contact": {
        "name": "Names & Contact Info",
        "color": "#fde68a",
    },
    "gov_financial": {
        "name": "Government / Financial ID",
        "color": "#fca5a5",
    },
    "credentials": {
        "name": "Passwords / API Keys / Credentials",
        "color": "#f87171",
    },
    "medical": {
        "name": "Medical / Sensitive Personal Info",
        "color": "#c4b5fd",
    },
    "employee_client": {
        "name": "Employee / Client / Volunteer Info",
        "color": "#93c5fd",
    },
    "confidential": {
        "name": "Confidential Org / Project Info",
        "color": "#6ee7b7",
    },
}

SEVERITY_RANK = {"high": 3, "medium": 2, "low": 1}


def _mk(m, category, label, severity, explanation, placeholder, group=0):
    return Finding(
        start=m.start(group),
        end=m.end(group),
        text=m.group(group),
        category=category,
        label=label,
        severity=severity,
        explanation=explanation,
        placeholder=placeholder,
    )


# ---------------------------------------------------------------------------
# 1. Names & contact info
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
NAME_RE = re.compile(
    # Only the trigger keyword is case-insensitive; the captured name itself must
    # actually be capitalized, or phrases like "client was diagnosed..." would
    # get misread as a name (re.IGNORECASE applied to the whole pattern would
    # let [A-Z] match lowercase letters too).
    r"(?:(?i:my name is|name|contact|patient|client|employee|volunteer))\s*[:\-]?\s+"
    r"([A-Z][a-z]+(?:\s[A-Z][a-z]+){1,2})"
)
ADDRESS_RE = re.compile(
    r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s){1,3}"
    r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct|Way)\b",
)


def detect_contact(text):
    out = []
    for m in EMAIL_RE.finditer(text):
        out.append(_mk(m, "contact", "Email address", "medium",
                        "Email addresses identify a specific person and can be used to re-contact or "
                        "impersonate them.", "[EMAIL]"))
    for m in PHONE_RE.finditer(text):
        out.append(_mk(m, "contact", "Phone number", "medium",
                        "Phone numbers are direct personal identifiers and enable unsolicited contact.",
                        "[PHONE]"))
    for m in NAME_RE.finditer(text):
        out.append(_mk(m, "contact", "Full name", "low",
                        "A named individual tied to this context becomes identifiable once shared.",
                        "[NAME]", group=1))
    for m in ADDRESS_RE.finditer(text):
        out.append(_mk(m, "contact", "Street address", "medium",
                        "A physical address is a sensitive personal identifier.", "[ADDRESS]"))
    return out


# ---------------------------------------------------------------------------
# 2. Government / financial identifiers
# ---------------------------------------------------------------------------

SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CARD_RE = re.compile(r"\b(?:\d{4}[ -]){3}\d{4}\b")
PASSPORT_RE = re.compile(r"passport\s*(?:no\.?|number)?\s*[:\-]?\s*([A-Z][0-9]{6,8})", re.IGNORECASE)
EIN_RE = re.compile(r"\b\d{2}-\d{7}\b")
BANK_ACCOUNT_RE = re.compile(
    r"(?:account\s*(?:number|no\.?|#)|routing\s*(?:number|no\.?|#))\s*[:\-]?\s*(\d{6,17})",
    re.IGNORECASE,
)


def _luhn_valid(number: str) -> bool:
    digits = [int(d) for d in number if d.isdigit()]
    if len(digits) < 13:
        return False
    checksum = 0
    parity = len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def detect_gov_financial(text):
    out = []
    for m in SSN_RE.finditer(text):
        out.append(_mk(m, "gov_financial", "Social Security Number", "high",
                        "SSNs are government identifiers that enable identity theft and fraud.", "[SSN]"))
    for m in CARD_RE.finditer(text):
        if _luhn_valid(m.group(0)):
            out.append(_mk(m, "gov_financial", "Credit/debit card number", "high",
                            "A valid card number could enable financial fraud if leaked.", "[CREDIT CARD]"))
    for m in PASSPORT_RE.finditer(text):
        out.append(_mk(m, "gov_financial", "Passport number", "high",
                        "Passport numbers are government identity documents tied to a specific person.",
                        "[PASSPORT]", group=1))
    for m in BANK_ACCOUNT_RE.finditer(text):
        out.append(_mk(m, "gov_financial", "Bank account / routing number", "high",
                        "Bank identifiers can be used to attempt unauthorized transfers.",
                        "[BANK ACCOUNT]", group=1))
    for m in EIN_RE.finditer(text):
        out.append(_mk(m, "gov_financial", "Tax ID (EIN)", "high",
                        "Employer/Tax ID numbers are sensitive financial identifiers.", "[TAX ID]"))
    return out


# ---------------------------------------------------------------------------
# 3. Passwords / API keys / credentials
# ---------------------------------------------------------------------------

AWS_KEY_RE = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
GITHUB_TOKEN_RE = re.compile(r"\bghp_[A-Za-z0-9]{36}\b")
SLACK_TOKEN_RE = re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,48}\b")
PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----")
GENERIC_SECRET_RE = re.compile(
    r"(?:api[_ -]?key|secret[_ -]?key|access[_ -]?token|password|pwd|secret)\s*(?:is|are|[:=])\s*"
    r"['\"]?([A-Za-z0-9_\-!@#$%^&*+=]{6,})['\"]?",
    re.IGNORECASE,
)


def detect_credentials(text):
    out = []
    for m in PRIVATE_KEY_RE.finditer(text):
        out.append(_mk(m, "credentials", "Private key block", "high",
                        "A private key grants direct access to systems or encrypted data.", "[PRIVATE KEY]"))
    for m in AWS_KEY_RE.finditer(text):
        out.append(_mk(m, "credentials", "AWS access key", "high",
                        "Cloud credentials can grant an attacker full access to infrastructure and billing.",
                        "[API KEY]"))
    for m in GITHUB_TOKEN_RE.finditer(text):
        out.append(_mk(m, "credentials", "GitHub access token", "high",
                        "A leaked token can grant access to private repositories.", "[API KEY]"))
    for m in SLACK_TOKEN_RE.finditer(text):
        out.append(_mk(m, "credentials", "Slack token", "high",
                        "A leaked token can grant access to a private workspace.", "[API KEY]"))
    for m in GENERIC_SECRET_RE.finditer(text):
        if any(r.search(m.group(1)) for r in (AWS_KEY_RE, GITHUB_TOKEN_RE, SLACK_TOKEN_RE)):
            continue
        out.append(_mk(m, "credentials", "Password / API key / secret", "high",
                        "Credentials pasted into a public AI tool can be logged or exposed, granting "
                        "unauthorized access.", "[CREDENTIAL]", group=1))
    return out


# ---------------------------------------------------------------------------
# 4. Medical / sensitive personal information
# ---------------------------------------------------------------------------

MEDICAL_CLAUSE_RE = re.compile(
    # Negated class (anything but a clause boundary) so the match isn't silently
    # killed by a character like ":" appearing before the next sentence-ending
    # punctuation (a fixed allow-list of characters was too strict). ":" and ";"
    # are themselves treated as boundaries too, so an unrelated clause like
    # "...and his account number: 12345" doesn't get swallowed into the match.
    r"(?:diagnosed with|diagnosis of|suffers from|being treated for|prescribed|"
    r"undergoing treatment for)\s+[^.,;:\n]{3,80}?(?=[.,;:\n]|$)",
    re.IGNORECASE,
)
MEDICAL_KEYWORD_RE = re.compile(
    r"\b(HIV[- ]positive|AIDS|psychiatric (?:hospital|ward|evaluation)|"
    r"mental health (?:condition|diagnosis|treatment)|in-patient rehab|substance abuse treatment)\b",
    re.IGNORECASE,
)
MEDICAL_ID_RE = re.compile(
    r"(?:medical record number|MRN|patient ID)\s*[:\-#]?\s*([A-Za-z0-9-]{4,15})",
    re.IGNORECASE,
)


def detect_medical(text):
    out = []
    for m in MEDICAL_CLAUSE_RE.finditer(text):
        out.append(_mk(m, "medical", "Medical condition / treatment", "high",
                        "Health information is highly sensitive and protected under privacy regulations "
                        "such as HIPAA.", "[MEDICAL INFO]"))
    for m in MEDICAL_KEYWORD_RE.finditer(text):
        out.append(_mk(m, "medical", "Sensitive health term", "high",
                        "References specific, sensitive health information about a person.",
                        "[MEDICAL INFO]"))
    for m in MEDICAL_ID_RE.finditer(text):
        out.append(_mk(m, "medical", "Medical record / patient ID", "high",
                        "A record number can be used to look up a specific patient's file.",
                        "[MEDICAL ID]", group=1))
    return out


# ---------------------------------------------------------------------------
# 5. Employee / client / volunteer information
# ---------------------------------------------------------------------------

EMPLOYEE_ID_RE = re.compile(r"\bemployee\s*(?:id|#|no\.?)?\s*[:\-]?\s*([A-Z]{0,3}-?\d{3,8})\b", re.IGNORECASE)
VOLUNTEER_ID_RE = re.compile(r"\bvolunteer\s*(?:id|#|no\.?)?\s*[:\-]?\s*([A-Z]{0,3}-?\d{3,8})\b", re.IGNORECASE)
CLIENT_ID_RE = re.compile(r"\bclient\s*(?:id|#|no\.?)?\s*[:\-]?\s*([A-Z]{0,3}-?\d{3,8})\b", re.IGNORECASE)
SALARY_RE = re.compile(r"salary of \$[\d,]+(?:\.\d+)?", re.IGNORECASE)


def detect_employee_client(text):
    out = []
    for regex, label in (
        (EMPLOYEE_ID_RE, "Employee ID"),
        (VOLUNTEER_ID_RE, "Volunteer ID"),
        (CLIENT_ID_RE, "Client ID"),
    ):
        for m in regex.finditer(text):
            out.append(_mk(m, "employee_client", label, "medium",
                            f"A {label.lower()} can identify a specific person's internal record.",
                            f"[{label.upper()}]", group=1))
    for m in SALARY_RE.finditer(text):
        out.append(_mk(m, "employee_client", "Salary figure", "medium",
                        "Compensation details are sensitive HR information.", "[SALARY]"))
    return out


# ---------------------------------------------------------------------------
# 6. Confidential organizational / project information
# ---------------------------------------------------------------------------

CONFIDENTIAL_CLAUSE_RE = re.compile(
    r"[^.\n]*\b(?:confidential|internal only|internal use only|do not distribute|do not share|"
    r"trade secret|proprietary|unreleased|not for public release|under embargo|"
    r"strictly confidential|NDA)\b[^.\n]*[.\n]?",
    re.IGNORECASE,
)


def detect_confidential(text):
    out = []
    for m in CONFIDENTIAL_CLAUSE_RE.finditer(text):
        out.append(_mk(m, "confidential", "Confidential organizational info", "medium",
                        "This sentence signals internal/confidential material that shouldn't leave the "
                        "organization.", "[CONFIDENTIAL INFO]"))
    return out


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

ALL_DETECTORS = [
    detect_contact,
    detect_gov_financial,
    detect_credentials,
    detect_medical,
    detect_employee_client,
    detect_confidential,
]


def run_all_detectors(text: str):
    findings = []
    for detector in ALL_DETECTORS:
        findings.extend(detector(text))
    return findings


def resolve_overlaps(findings):
    """Keep the earliest / longest / highest-severity match when spans overlap."""
    ordered = sorted(
        findings,
        key=lambda f: (f.start, -(f.end - f.start), -SEVERITY_RANK[f.severity]),
    )
    result = []
    last_end = -1
    for f in ordered:
        if f.start >= last_end:
            result.append(f)
            last_end = f.end
    return result
