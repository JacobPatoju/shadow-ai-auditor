"""
Shadow AI Privacy Auditor - Streamlit app.

Everything runs client-side in the Streamlit server process spun up for
this session; no text is written to disk, logged, or sent to any third
party API. That "your text never leaves this tool" property is itself
part of the privacy design (see docs/architecture.md).
"""

import html
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).parent))
from detectors import run_all_detectors, resolve_overlaps, CATEGORIES  # noqa: E402
from redactor import apply_redactions  # noqa: E402

st.set_page_config(page_title="Shadow AI Privacy Auditor", page_icon="🕵️", layout="wide")

st.title("🕵️ Shadow AI Privacy Auditor")
st.caption(
    "Catch sensitive info before you paste it into ChatGPT, Gemini, Copilot, or any public AI tool. "
    "Everything runs in this session only -- nothing you type is stored or sent anywhere else."
)

if "findings" not in st.session_state:
    st.session_state.findings = []
if "scanned_text" not in st.session_state:
    st.session_state.scanned_text = ""
if "keep" not in st.session_state:
    st.session_state.keep = {}

text = st.text_area(
    "Paste the text you're about to send to an AI tool:",
    height=220,
    key="input_text",
    placeholder=(
        "e.g. Hi, can you help me rewrite this email to john.smith@acme.com about the Q3 layoffs? "
        "His employee ID is E-48213 and his password for the HR portal is Summer2024!"
    ),
)

col1, col2 = st.columns([1, 1])
with col1:
    scan = st.button("🔍 Scan for sensitive info", type="primary", use_container_width=True)
with col2:
    clear = st.button("Clear", use_container_width=True)

if clear:
    st.session_state.findings = []
    st.session_state.scanned_text = ""
    st.session_state.keep = {}
    st.rerun()

if scan:
    st.session_state.scanned_text = text
    findings = resolve_overlaps(run_all_detectors(text))
    st.session_state.findings = findings
    st.session_state.keep = {i: True for i in range(len(findings))}

findings = st.session_state.findings
scanned_text = st.session_state.scanned_text

if scanned_text and findings:
    st.subheader(f"⚠️ Found {len(findings)} potential issue(s)")

    legend_html = "&nbsp;&nbsp;".join(
        f'<span style="background:{v["color"]};padding:3px 10px;border-radius:12px;'
        f'font-size:12px;color:#111">{v["name"]}</span>'
        for v in CATEGORIES.values()
    )
    st.markdown(legend_html, unsafe_allow_html=True)
    st.write("")

    st.markdown("**Highlighted preview** (hover a highlight to see why it's risky):")
    pieces = []
    last = 0
    for f in findings:
        pieces.append(html.escape(scanned_text[last : f.start]))
        color = CATEGORIES[f.category]["color"]
        pieces.append(
            f'<mark style="background:{color};border-radius:3px;padding:1px 3px" '
            f'title="{html.escape(f.label)}: {html.escape(f.explanation)}">'
            f'{html.escape(f.text)}</mark>'
        )
        last = f.end
    pieces.append(html.escape(scanned_text[last:]))
    st.markdown(
        f'<div style="white-space:pre-wrap;line-height:1.7;border:1px solid rgba(128,128,128,0.4);'
        f'border-radius:8px;padding:16px">{"".join(pieces)}</div>',
        unsafe_allow_html=True,
    )

    st.write("")
    st.markdown("**Review each finding.** Uncheck \"Redact\" to keep a false positive unchanged in the output.")

    severity_badge = {"high": "🔴 High", "medium": "🟠 Medium", "low": "🟡 Low"}
    for i, f in enumerate(findings):
        c1, c2, c3, c4 = st.columns([0.7, 1.6, 1.3, 3.2])
        with c1:
            st.session_state.keep[i] = st.checkbox(
                "Redact", value=st.session_state.keep.get(i, True), key=f"keep_{i}"
            )
        with c2:
            st.code(f.text, language=None)
        with c3:
            st.markdown(f"**{CATEGORIES[f.category]['name']}**  \n{severity_badge[f.severity]}")
        with c4:
            st.caption(f.explanation)

    enabled = {i for i, v in st.session_state.keep.items() if v}
    redacted = apply_redactions(scanned_text, findings, enabled)

    st.subheader("✅ Safer, redacted version")
    st.text_area("Redacted output", value=redacted, height=200, key="redacted_output", label_visibility="collapsed")

    components.html(
        f"""
        <textarea id="copy-src" style="display:none">{html.escape(redacted)}</textarea>
        <button id="copy-btn" onclick="
            navigator.clipboard.writeText(document.getElementById('copy-src').value);
            document.getElementById('copy-btn').innerText = '✅ Copied!';
            setTimeout(() => document.getElementById('copy-btn').innerText = '📋 Copy safe text', 1500);
        " style="padding:8px 18px;border-radius:6px;border:1px solid #888;cursor:pointer;
                  background:#f0f2f6;font-size:14px;">📋 Copy safe text</button>
        """,
        height=45,
    )

elif scanned_text and not findings:
    st.success("✅ No sensitive information detected. This looks safe to share as-is.")

with st.expander("What does this tool detect?"):
    for meta in CATEGORIES.values():
        st.markdown(f"- **{meta['name']}**")
    st.caption(
        "Detection combines structural pattern matching (regex, format + checksum validation) with "
        "context-triggered rules (a keyword like \"employee id:\" or \"diagnosed with\" must be present) "
        "to minimize both missed detections and over-redaction. See docs/architecture.md for details."
    )

st.divider()
st.caption(
    "Built for the CDF Shadow AI Hackathon. All example data used in testing is fictional. "
    "This tool does not store, log, or transmit any text you enter."
)
