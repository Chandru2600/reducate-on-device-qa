"""Presentation helpers and restrained editorial styles for Curriculum Lens.

All styling uses local system fonts and static CSS — no external CDN requests,
no JavaScript trackers, and no duplication of retrieval or LLM logic.
"""

from __future__ import annotations

import html
import re
from typing import Dict, List, Tuple

from src.rag_pipeline import RAGResponse

# Verified directly against data/index/chunks_cs700_ov120.json (PDF pp. 10, 59, 77-78, 93)
# plus one verified-absent question to demonstrate honest abstention.
EXAMPLE_QUESTIONS: List[Tuple[str, str]] = [
    (
        "ML prerequisites",
        "What are the prerequisites for Machine Learning (ABAI2005L)?",
    ),
    (
        "Graduation credits",
        "How many total credits are required for graduation?",
    ),
    (
        "Deep Learning grading",
        "What is the assessment scheme for Deep Learning (ABAI2008L)?",
    ),
    (
        "Tuition fee (not in PDF)",
        "What is the annual tuition fee for the B.Tech AI program?",
    ),
]

CUSTOM_CSS = """
<style>
  :root {
    --cl-bg: #F7F5F0;
    --cl-surface: #FFFFFF;
    --cl-surface-muted: #EFECE5;
    --cl-ink: #1A2332;
    --cl-ink-secondary: #425062;
    --cl-ink-muted: #566476;
    --cl-border: #D9D4C9;
    --cl-border-strong: #C2BCB0;
    --cl-accent: #1B5E63;
    --cl-accent-hover: #14484C;
    --cl-accent-soft: #E8F1F1;
    --cl-accent-border: #B8CECF;
    --cl-ok: #266041;
    --cl-warn: #8A5314;
    --cl-warn-soft: #F7F0E4;
    --cl-err: #8F2D2D;
    --cl-err-soft: #F8ECEC;
    --cl-err-border: #DFBABA;
    --cl-serif: Georgia, Cambria, "Times New Roman", Times, serif;
    --cl-sans: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    --cl-mono: "Cascadia Code", "Consolas", ui-monospace, SFMono-Regular, Menlo, monospace;
  }

  /* Page canvas & reading measure */
  html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--cl-bg);
    color: var(--cl-ink);
    font-family: var(--cl-sans);
  }

  [data-testid="stHeader"] {
    background-color: var(--cl-bg);
    border-bottom: none;
  }

  [data-testid="stToolbar"] {
    opacity: 0.55;
  }
  [data-testid="stToolbar"]:hover {
    opacity: 1;
  }

  /* Hide sidebar toggle since context & controls live in the side column */
  [data-testid="collapsedControl"],
  [data-testid="stSidebarCollapsedControl"] {
    display: none !important;
  }

  #MainMenu, footer, [data-testid="stDecoration"] {
    display: none !important;
  }

  [data-testid="stMainBlockContainer"] {
    max-width: 1180px;
    padding-top: 3.75rem;
    padding-bottom: 3rem;
    padding-left: 2rem;
    padding-right: 2rem;
  }

  /* Masthead */
  .cl-masthead {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 1rem 2rem;
    padding-bottom: 1.1rem;
    margin-bottom: 1.65rem;
    border-bottom: 1.5px solid var(--cl-ink);
  }

  .cl-masthead .cl-brand-eyebrow {
    font-family: var(--cl-mono) !important;
    font-size: 0.72rem !important;
    line-height: 1.2 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    color: var(--cl-accent) !important;
    margin: 0 0 0.25rem 0 !important;
  }

  .cl-brand-title {
    font-family: var(--cl-serif);
    font-size: clamp(1.8rem, 2.8vw, 2.35rem);
    font-weight: 700;
    line-height: 1.12;
    letter-spacing: -0.02em;
    color: var(--cl-ink);
    margin: 0;
  }

  .cl-brand-subtitle {
    font-family: var(--cl-sans);
    font-size: 0.96rem;
    line-height: 1.45;
    color: var(--cl-ink-secondary);
    margin: 0.35rem 0 0 0;
    max-width: 42rem;
  }

  .cl-status-stack {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 0.25rem;
    text-align: right;
  }

  .cl-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-family: var(--cl-mono);
    font-size: 0.76rem;
    line-height: 1;
    padding: 0.42rem 0.65rem;
    border-radius: 3px;
    border: 1px solid var(--cl-border);
    background-color: var(--cl-surface);
    color: var(--cl-ink);
    white-space: nowrap;
  }

  .cl-status-pill--ok {
    border-color: var(--cl-accent-border);
    background-color: var(--cl-accent-soft);
    color: var(--cl-accent-hover);
  }

  .cl-status-pill--warn {
    border-color: #D7C2A0;
    background-color: var(--cl-warn-soft);
    color: var(--cl-warn);
  }

  .cl-status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background-color: currentColor;
    flex-shrink: 0;
  }

  .cl-local-note {
    font-size: 0.78rem;
    color: var(--cl-ink-muted);
    margin: 0;
  }

  /* Section headings */
  .cl-section-label {
    font-family: var(--cl-mono);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--cl-ink-muted);
    margin: 0 0 0.5rem 0;
  }

  .cl-section-heading {
    font-family: var(--cl-serif);
    font-size: 1.25rem;
    font-weight: 600;
    letter-spacing: -0.01em;
    color: var(--cl-ink);
    margin: 0 0 0.15rem 0;
  }

  .cl-section-meta {
    font-size: 0.85rem;
    color: var(--cl-ink-muted);
    margin: 0 0 0.85rem 0;
  }

  /* Question composer surface */
  [data-testid="stForm"] {
    background-color: var(--cl-surface);
    border: 1px solid var(--cl-border);
    border-radius: 5px;
    padding: 1.15rem 1.25rem 1rem 1.25rem;
    margin-bottom: 0.7rem;
  }

  [data-testid="stTextInput"] label p {
    font-family: var(--cl-serif) !important;
    font-size: 1.08rem !important;
    font-weight: 600 !important;
    color: var(--cl-ink) !important;
    margin-bottom: 0.25rem !important;
  }

  [data-testid="stTextInput"] input {
    background-color: var(--cl-bg) !important;
    border: 1px solid var(--cl-border-strong) !important;
    border-radius: 4px !important;
    color: var(--cl-ink) !important;
    font-size: 0.98rem !important;
    padding: 0.65rem 0.8rem !important;
    min-height: 2.75rem !important;
  }

  [data-testid="stTextInput"] input:focus {
    border-color: var(--cl-accent) !important;
    box-shadow: 0 0 0 2px rgba(27, 94, 99, 0.22) !important;
    background-color: var(--cl-surface) !important;
  }

  [data-testid="stTextInput"] input::placeholder {
    color: var(--cl-ink-muted) !important;
  }

  /* Primary & secondary buttons */
  button[kind="primary"],
  button[kind="primaryFormSubmit"] {
    background-color: var(--cl-accent) !important;
    border: 1px solid var(--cl-accent) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    border-radius: 4px !important;
    min-height: 2.55rem !important;
    padding: 0.45rem 1.1rem !important;
    transition: background-color 140ms ease, border-color 140ms ease;
  }

  button[kind="primary"]:hover,
  button[kind="primaryFormSubmit"]:hover {
    background-color: var(--cl-accent-hover) !important;
    border-color: var(--cl-accent-hover) !important;
  }

  button[kind="secondary"],
  button[kind="secondaryFormSubmit"] {
    background-color: var(--cl-surface) !important;
    border: 1px solid var(--cl-border) !important;
    color: var(--cl-ink-secondary) !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    border-radius: 4px !important;
    min-height: 2.25rem !important;
    padding: 0.35rem 0.7rem !important;
    transition: border-color 140ms ease, background-color 140ms ease, color 140ms ease;
  }

  button[kind="secondary"]:hover,
  button[kind="secondaryFormSubmit"]:hover {
    border-color: var(--cl-accent) !important;
    background-color: var(--cl-accent-soft) !important;
    color: var(--cl-accent-hover) !important;
  }

  button:focus-visible,
  summary:focus-visible,
  a:focus-visible,
  input:focus-visible,
  [role="radio"]:focus-visible {
    outline: 2px solid var(--cl-accent) !important;
    outline-offset: 2px !important;
  }

  /* Answer card */
  .cl-answer-card {
    background-color: var(--cl-surface);
    border: 1px solid var(--cl-border);
    border-left: 3px solid var(--cl-accent);
    border-radius: 4px;
    padding: 1.35rem 1.5rem 1.2rem 1.5rem;
    margin: 1.1rem 0 1.45rem 0;
  }

  .cl-answer-card--abstain {
    background-color: var(--cl-warn-soft);
    border-color: #DFCFAF;
    border-left: 3px solid var(--cl-warn);
  }

  .cl-answer-eyebrow {
    font-family: var(--cl-mono);
    font-size: 0.71rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--cl-accent);
    margin: 0 0 0.55rem 0;
  }

  .cl-answer-card--abstain .cl-answer-eyebrow {
    color: var(--cl-warn);
  }

  .cl-answer-title {
    font-family: var(--cl-serif);
    font-size: 1.12rem;
    font-weight: 600;
    color: var(--cl-ink);
    margin: 0 0 0.45rem 0;
  }

  .cl-answer-question {
    font-size: 0.85rem;
    color: var(--cl-ink-muted);
    margin: 0 0 0.85rem 0;
    padding-bottom: 0.65rem;
    border-bottom: 1px solid #EAE6DC;
  }

  .cl-answer-body {
    font-family: var(--cl-sans);
    font-size: 1.03rem;
    line-height: 1.65;
    color: var(--cl-ink);
    max-width: 66ch;
    margin: 0;
  }

  .cl-answer-body p {
    margin: 0 0 0.65rem 0;
  }

  .cl-answer-body p:last-child {
    margin-bottom: 0;
  }

  .cl-answer-body ul {
    margin: 0.25rem 0 0.5rem 1.15rem;
    padding: 0;
  }

  .cl-answer-body li {
    margin-bottom: 0.3rem;
  }

  .cl-inline-cite,
  .cl-inline-cite:link,
  .cl-inline-cite:visited {
    display: inline-block;
    font-family: var(--cl-mono);
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--cl-accent-hover) !important;
    background-color: var(--cl-accent-soft);
    border: 1px solid var(--cl-accent-border);
    border-radius: 3px;
    padding: 0.04rem 0.36rem;
    text-decoration: none !important;
    vertical-align: baseline;
    margin: 0 0.08rem;
  }

  .cl-inline-cite:hover {
    background-color: var(--cl-accent);
    color: #FFFFFF;
    border-color: var(--cl-accent);
  }

  .cl-citation-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45rem 0.55rem;
    margin-top: 1rem;
    padding-top: 0.8rem;
    border-top: 1px solid #EAE6DC;
  }

  .cl-citation-label {
    font-family: var(--cl-mono);
    font-size: 0.74rem;
    color: var(--cl-ink-muted);
    margin-right: 0.15rem;
  }

  .cl-cite-chip {
    display: inline-flex;
    align-items: center;
    font-family: var(--cl-mono);
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--cl-accent-hover) !important;
    background-color: var(--cl-accent-soft);
    border: 1px solid var(--cl-accent-border);
    border-radius: 3px;
    padding: 0.22rem 0.52rem;
    text-decoration: none !important;
    transition: background-color 140ms ease, color 140ms ease, border-color 140ms ease;
  }

  .cl-cite-chip:hover {
    background-color: var(--cl-accent);
    border-color: var(--cl-accent);
    color: #FFFFFF !important;
  }

  .cl-cite-none {
    font-size: 0.84rem;
    color: var(--cl-ink-muted);
    font-style: italic;
  }

  .cl-answer-note {
    font-size: 0.83rem;
    line-height: 1.45;
    color: var(--cl-ink-muted);
    margin: 0.7rem 0 0 0;
  }

  /* Idle welcome state (understated, not a marketing hero) */
  .cl-empty-state {
    background-color: transparent;
    border-top: 1px solid var(--cl-border);
    padding: 1.25rem 0.1rem 0.5rem 0.1rem;
    margin-top: 0.9rem;
  }

  .cl-empty-title {
    font-family: var(--cl-serif);
    font-size: 1.08rem;
    font-weight: 600;
    color: var(--cl-ink);
    margin: 0 0 0.35rem 0;
  }

  .cl-empty-body {
    font-size: 0.92rem;
    line-height: 1.55;
    color: var(--cl-ink-secondary);
    max-width: 60ch;
    margin: 0;
  }

  /* Actionable error / notice callouts */
  .cl-callout {
    border-radius: 4px;
    padding: 0.85rem 1.05rem;
    margin: 0.75rem 0 1rem 0;
    border: 1px solid var(--cl-border);
    background-color: var(--cl-surface);
  }

  .cl-callout--error {
    background-color: var(--cl-err-soft);
    border-color: var(--cl-err-border);
    border-left: 3px solid var(--cl-err);
  }

  .cl-callout--warn {
    background-color: var(--cl-warn-soft);
    border-color: #DFCFAF;
    border-left: 3px solid var(--cl-warn);
  }

  .cl-callout-title {
    font-weight: 600;
    font-size: 0.9rem;
    color: var(--cl-ink);
    margin: 0 0 0.2rem 0;
  }

  .cl-callout--error .cl-callout-title {
    color: var(--cl-err);
  }

  .cl-callout--warn .cl-callout-title {
    color: var(--cl-warn);
  }

  .cl-callout-body {
    font-size: 0.87rem;
    line-height: 1.48;
    color: var(--cl-ink-secondary);
    margin: 0;
  }

  /* Evidence expanders */
  .cl-evidence-anchor {
    display: block;
    scroll-margin-top: 4.5rem;
    height: 0;
  }

  .cl-evidence-header {
    margin-top: 0.25rem;
    margin-bottom: 0.7rem;
    padding-top: 1.15rem;
    border-top: 1px solid var(--cl-border);
  }

  [data-testid="stExpander"] {
    background-color: var(--cl-surface) !important;
    border: 1px solid var(--cl-border) !important;
    border-radius: 4px !important;
    margin-bottom: 0.55rem !important;
  }

  [data-testid="stExpander"] details {
    border: none !important;
  }

  [data-testid="stExpander"] summary {
    padding: 0.7rem 0.95rem !important;
    font-family: var(--cl-sans) !important;
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    color: var(--cl-ink) !important;
  }

  [data-testid="stExpander"] summary:hover {
    background-color: var(--cl-surface-muted) !important;
    color: var(--cl-accent-hover) !important;
  }

  .cl-passage-text {
    font-family: var(--cl-sans);
    font-size: 0.9rem;
    line-height: 1.6;
    color: var(--cl-ink);
    background-color: #FAF9F6;
    border: 1px solid #EAE6DC;
    border-radius: 3px;
    padding: 0.85rem 1rem;
    white-space: pre-wrap;
    word-break: break-word;
    margin: 0;
  }

  .cl-passage-meta {
    font-family: var(--cl-mono) !important;
    font-size: 0.74rem !important;
    color: var(--cl-ink-muted) !important;
    margin: 0.75rem 0 0.15rem 0 !important;
    line-height: 1.4 !important;
  }

  .cl-best-match-tag {
    display: inline-block;
    font-family: var(--cl-mono);
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--cl-accent-hover);
    background-color: var(--cl-accent-soft);
    border: 1px solid var(--cl-accent-border);
    border-radius: 3px;
    padding: 0.14rem 0.42rem;
    margin-bottom: 0.5rem;
  }

  /* Retrieval details table */
  .cl-details-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
    gap: 0.65rem 1rem;
    padding-bottom: 0.8rem;
    margin-bottom: 0.8rem;
    border-bottom: 1px solid #EAE6DC;
  }

  .cl-kv-label {
    font-family: var(--cl-mono);
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--cl-ink-muted);
    margin: 0 0 0.15rem 0;
  }

  .cl-kv-val {
    font-family: var(--cl-mono);
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--cl-ink);
    margin: 0;
  }

  .cl-table-wrap {
    overflow-x: auto;
  }

  .cl-table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--cl-mono);
    font-size: 0.78rem;
  }

  .cl-table th {
    text-align: left;
    font-weight: 600;
    color: var(--cl-ink-muted);
    padding: 0.4rem 0.55rem;
    border-bottom: 1px solid var(--cl-border);
    white-space: nowrap;
  }

  .cl-table td {
    padding: 0.4rem 0.55rem;
    border-bottom: 1px solid #EFECE5;
    color: var(--cl-ink);
    white-space: nowrap;
  }

  /* Keep section labels & answer eyebrow sized accurately over Streamlit markdown defaults */
  .cl-section-label,
  .cl-answer-eyebrow,
  .cl-kv-label {
    font-family: var(--cl-mono) !important;
    font-size: 0.72rem !important;
    line-height: 1.25 !important;
  }

  .cl-section-meta,
  .cl-answer-question,
  .cl-answer-note,
  .cl-local-note,
  .cl-controls-note {
    line-height: 1.45 !important;
  }

  .cl-spec-val {
    text-align: right;
    word-break: break-word;
  }

  .cl-doc-title {
    margin-bottom: 0.35rem !important;
  }

  .cl-answer-card {
    margin-bottom: 1.45rem;
  }

  [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    padding: 0.85rem 1rem 0.9rem 1rem !important;
  }
  .cl-side-card {
    background-color: var(--cl-surface-muted);
    border: 1px solid var(--cl-border);
    border-radius: 5px;
    padding: 1.05rem 1.15rem;
    margin-bottom: 1.15rem;
  }

  .cl-doc-title {
    font-family: var(--cl-serif);
    font-size: 0.99rem;
    font-weight: 600;
    line-height: 1.38;
    color: var(--cl-ink);
    margin: 0 0 0.35rem 0;
  }

  .cl-doc-publisher {
    font-size: 0.82rem;
    line-height: 1.42;
    color: var(--cl-ink-secondary);
    margin: 0 0 0.75rem 0;
  }

  .cl-spec-list {
    margin: 0;
    padding-top: 0.65rem;
    border-top: 1px solid var(--cl-border);
    display: flex;
    flex-direction: column;
    gap: 0.4rem;
  }

  .cl-spec-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.75rem;
    font-size: 0.81rem;
    line-height: 1.35;
  }

  .cl-spec-key {
    color: var(--cl-ink-muted);
    flex-shrink: 0;
  }

  .cl-spec-val {
    color: var(--cl-ink);
    font-family: var(--cl-mono);
    font-size: 0.76rem;
    text-align: right;
    word-break: break-word;
  }

  .cl-spec-val--ok {
    color: var(--cl-ok);
    font-weight: 600;
  }

  .cl-spec-val--warn {
    color: var(--cl-warn);
    font-weight: 600;
  }

  .cl-controls-header {
    font-family: var(--cl-serif);
    font-size: 1.02rem;
    font-weight: 600;
    color: var(--cl-ink);
    margin: 0.2rem 0 0.55rem 0;
    padding-bottom: 0.4rem;
    border-bottom: 1px solid var(--cl-border);
  }

  .cl-controls-note {
    font-size: 0.79rem;
    line-height: 1.42;
    color: var(--cl-ink-muted);
    margin: 0.4rem 0 0 0;
  }

  [data-testid="stRadio"] label p {
    font-size: 0.88rem !important;
    color: var(--cl-ink) !important;
  }

  [data-testid="stRadio"] [data-testid="stCaptionContainer"] p {
    font-size: 0.78rem !important;
    line-height: 1.35 !important;
    color: var(--cl-ink-muted) !important;
  }

  [data-testid="stSelectbox"] label p,
  [data-testid="stSlider"] label p {
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    color: var(--cl-ink) !important;
  }

  /* Responsive stacking & comfortable narrow gutters */
  @media (max-width: 900px) {
    [data-testid="stMainBlockContainer"] {
      padding-left: 1.15rem;
      padding-right: 1.15rem;
      padding-top: 3.5rem;
    }

    .cl-masthead {
      flex-direction: column;
      align-items: flex-start;
      gap: 0.75rem;
    }

    .cl-status-stack {
      align-items: flex-start;
      text-align: left;
    }

    .cl-answer-card {
      padding: 1.05rem 1.1rem;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      transition: none !important;
      animation: none !important;
    }
  }
</style>
"""


def render_header(model_ready: bool, index_ready: bool, chunk_count: int = 0) -> str:
    """Return the masthead HTML with honest local readiness status."""
    if model_ready and index_ready:
        status_cls = "cl-status-pill--ok"
        status_text = f"Model ready · Index ready ({chunk_count:,} passages)"
    elif index_ready and not model_ready:
        status_cls = "cl-status-pill--warn"
        status_text = "Index ready · Local model missing"
    elif model_ready and not index_ready:
        status_cls = "cl-status-pill--warn"
        status_text = "Model ready · Document index unavailable"
    else:
        status_cls = "cl-status-pill--warn"
        status_text = "Setup needed · Model & index unavailable"

    return (
        '<header class="cl-masthead">'
        '  <div>'
        '    <p class="cl-brand-eyebrow">Academic Document Workspace</p>'
        '    <h1 class="cl-brand-title">Curriculum Lens</h1>'
        '    <p class="cl-brand-subtitle">'
        '      Explore the AI curriculum with answers grounded in the source document.'
        '    </p>'
        '  </div>'
        '  <div class="cl-status-stack">'
        f'    <div class="cl-status-pill {status_cls}" role="status" aria-live="polite">'
        '      <span class="cl-status-dot" aria-hidden="true"></span>'
        f'      <span>{html.escape(status_text)}</span>'
        '    </div>'
        '    <p class="cl-local-note">Runs locally on this machine during search &amp; generation</p>'
        '  </div>'
        '</header>'
    )


def _format_inline_text(line: str, valid_pages: set[int]) -> str:
    """Escape text, apply minimal **bold** formatting, and link ONLY validated [Page X] tags."""
    escaped = html.escape(line)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)

    def _replace_cite(match: re.Match[str]) -> str:
        page_num = int(match.group(1))
        if page_num in valid_pages:
            return (
                f'<a class="cl-inline-cite" href="#evidence-page-{page_num}" '
                f'title="Jump to source passage from PDF page {page_num}">p. {page_num}</a>'
            )
        return match.group(0)

    return re.sub(r"\[[Pp]ages?\s+(\d{1,4})\]", _replace_cite, escaped)


def _format_answer_body(answer: str, valid_pages: List[int]) -> str:
    """Convert short plain/bullet answer text into clean semantic HTML paragraphs and lists."""
    valid_set = set(valid_pages)
    lines = [ln.strip() for ln in answer.strip().splitlines()]
    parts: List[str] = []
    list_items: List[str] = []

    def _flush_list() -> None:
        if list_items:
            parts.append("<ul>" + "".join(list_items) + "</ul>")
            list_items.clear()

    for line in lines:
        if not line:
            _flush_list()
            continue
        if re.match(r"^[-*•]\s+", line):
            item_text = re.sub(r"^[-*•]\s+", "", line)
            list_items.append(f"<li>{_format_inline_text(item_text, valid_set)}</li>")
        else:
            _flush_list()
            parts.append(f"<p>{_format_inline_text(line, valid_set)}</p>")
    _flush_list()
    return "".join(parts) if parts else f"<p>{html.escape(answer)}</p>"


def render_answer_card(resp: RAGResponse) -> str:
    """Render the answer card clearly separated from source passages.

    Strictly uses backend-validated `resp.cited_pages`; never invents a page citation.
    """
    q_html = html.escape(resp.question)

    if resp.abstained:
        note_html = (
            f'<p class="cl-answer-note">{html.escape(resp.warning)}</p>'
            if resp.warning
            else ""
        )
        return (
            '<section class="cl-answer-card cl-answer-card--abstain" aria-label="Answer">'
            '  <p class="cl-answer-eyebrow">Not found in this document</p>'
            f'  <p class="cl-answer-question">Question: {q_html}</p>'
            '  <div class="cl-answer-body">'
            f'    <p>{html.escape(resp.answer)}</p>'
            '  </div>'
            f'  {note_html}'
            '</section>'
        )

    body_html = _format_answer_body(resp.answer, resp.cited_pages)

    if resp.cited_pages:
        chips = "".join(
            f'<a class="cl-cite-chip" href="#evidence-page-{p}" '
            f'title="Jump to excerpt on PDF page {p}">p. {p}</a>'
            for p in resp.cited_pages
        )
        cite_row = (
            '<div class="cl-citation-row" aria-label="Validated citations">'
            '  <span class="cl-citation-label">Cited pages:</span>'
            f'  {chips}'
            '</div>'
        )
    else:
        cite_row = (
            '<div class="cl-citation-row">'
            '  <span class="cl-citation-label">Cited pages:</span>'
            '  <span class="cl-cite-none">None cited inline — review supporting passages below.</span>'
            '</div>'
        )

    note_html = (
        f'<p class="cl-answer-note">{html.escape(resp.warning)}</p>'
        if resp.warning
        else ""
    )

    return (
        '<section class="cl-answer-card" aria-label="Answer">'
        '  <p class="cl-answer-eyebrow">Answer from local model</p>'
        f'  <p class="cl-answer-question">Question: {q_html}</p>'
        f'  <div class="cl-answer-body">{body_html}</div>'
        f'  {cite_row}'
        f'  {note_html}'
        '</section>'
    )


def render_callout(title: str, body: str, kind: str = "warn") -> str:
    cls = "cl-callout--error" if kind == "error" else "cl-callout--warn"
    return (
        f'<div class="cl-callout {cls}" role="alert">'
        f'  <p class="cl-callout-title">{html.escape(title)}</p>'
        f'  <p class="cl-callout-body">{html.escape(body)}</p>'
        '</div>'
    )


def render_document_card(
    meta: Dict[str, object],
    fallback_filename: str,
    embedding_model_name: str,
    model_name: str,
    model_params: str,
    model_license: str,
    model_ready: bool,
    index_ready: bool,
    chunk_count: int,
) -> str:
    title = str(meta.get("title") or meta.get("original_filename") or fallback_filename)
    publisher = str(meta.get("publisher_owner") or "Source document metadata unavailable")
    page_count = meta.get("page_count")
    non_empty = meta.get("non_empty_pages")
    pages_str = (
        f"{page_count} pages ({non_empty} with text)"
        if page_count and non_empty
        else (f"{page_count} pages" if page_count else "Unknown")
    )
    accessed = str(meta.get("download_access_date") or "Unknown")

    idx_cls = "cl-spec-val--ok" if index_ready else "cl-spec-val--warn"
    idx_val = f"Ready ({chunk_count:,} chunks)" if index_ready else "Unavailable"
    mdl_cls = "cl-spec-val--ok" if model_ready else "cl-spec-val--warn"
    mdl_val = "Ready (local CPU)" if model_ready else "Missing"
    short_emb = embedding_model_name.split("/")[-1]

    return (
        '<aside class="cl-side-card" aria-label="Document and system status">'
        '  <p class="cl-section-label">Source document</p>'
        f'  <p class="cl-doc-title">{html.escape(title)}</p>'
        f'  <p class="cl-doc-publisher">{html.escape(publisher)}</p>'
        '  <div class="cl-spec-list">'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Length</span><span class="cl-spec-val">{html.escape(pages_str)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Accessed</span><span class="cl-spec-val">{html.escape(accessed)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Index</span><span class="cl-spec-val {idx_cls}">{html.escape(idx_val)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Local model</span><span class="cl-spec-val {mdl_cls}">{html.escape(mdl_val)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Model</span><span class="cl-spec-val">{html.escape(model_name)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Size / License</span><span class="cl-spec-val">{html.escape(model_params.split()[0])} · {html.escape(model_license)}</span></div>'
        f'    <div class="cl-spec-row"><span class="cl-spec-key">Embeddings</span><span class="cl-spec-val">{html.escape(short_emb)}</span></div>'
        '  </div>'
        '</aside>'
    )


def render_passage_html(text: str, is_best: bool = False) -> str:
    tag = '<span class="cl-best-match-tag">Best match</span>' if is_best else ""
    return f'{tag}<pre class="cl-passage-text">{html.escape(text)}</pre>'


def render_retrieval_details(
    resp: RAGResponse,
    retrieval_mode: str,
    chunk_size: int,
    top_k: int,
    min_sim: float,
) -> str:
    mode_label = "Hybrid (FAISS + BM25 RRF)" if retrieval_mode == "hybrid" else "Dense (FAISS cosine)"
    summary_items = [
        ("Method", mode_label),
        ("Passage size", f"{chunk_size:,} chars"),
        ("Cutoff", f"{min_sim:.2f} cosine"),
        ("Top match", f"{resp.top_dense_score:.3f}"),
        ("Search time", f"{resp.retrieval_time_s:.2f} s"),
        ("Draft time", f"{resp.generation_time_s:.2f} s"),
        ("Total time", f"{resp.total_time_s:.2f} s"),
        ("Passages", f"{len(resp.passages)} / {top_k}"),
    ]
    kv_html = "".join(
        f'<div><p class="cl-kv-label">{html.escape(k)}</p><p class="cl-kv-val">{html.escape(v)}</p></div>'
        for k, v in summary_items
    )

    if retrieval_mode == "hybrid":
        headers = "<tr><th>Rank</th><th>Page</th><th>RRF</th><th>Cosine</th><th>BM25</th></tr>"
        rows = "".join(
            f"<tr><td>{rc.rank}</td><td>p. {rc.chunk.page_number}</td>"
            f"<td>{rc.score:.4f}</td><td>{rc.dense_score:.3f}</td><td>{rc.bm25_score:.2f}</td></tr>"
            for rc in resp.passages
        )
    else:
        headers = "<tr><th>Rank</th><th>Page</th><th>Cosine</th><th>Chunk ID</th></tr>"
        rows = "".join(
            f"<tr><td>{rc.rank}</td><td>p. {rc.chunk.page_number}</td>"
            f"<td>{rc.dense_score:.3f}</td><td>{rc.chunk.chunk_id}</td></tr>"
            for rc in resp.passages
        )

    return (
        f'<div class="cl-details-grid">{kv_html}</div>'
        '<div class="cl-table-wrap">'
        f'  <table class="cl-table"><thead>{headers}</thead><tbody>{rows}</tbody></table>'
        '</div>'
    )


def friendly_retriever_error(exc: Exception) -> Tuple[str, str]:
    """Map low-level retriever errors to calm, actionable guidance without stack traces."""
    msg = str(exc).lower()
    if "not found" in msg or "no such file" in msg:
        return (
            "Curriculum PDF or index is missing",
            "Place the PDF file in the data/ folder (see README.md for the official download command), "
            "then run python -m src.ingest --chunk-size 700 --chunk-overlap 120 --tag cs700_ov120 and refresh this page.",
        )
    if "offline" in msg or "local_files_only" in msg or "huggingface" in msg:
        return (
            "Embedding model is not cached locally",
            "Run pytest tests/test_pipeline.py once while online to cache sentence-transformers/all-MiniLM-L6-v2, "
            "then refresh this page to continue offline.",
        )
    return (
        "Could not load the document index",
        "Check that data/B.Tech-AI-Curriculum-AY-2024-28.pdf and data/index/ are intact and readable, "
        "or rebuild the index with python -m src.ingest. Then refresh this page.",
    )


def friendly_llm_error(exc: Exception) -> Tuple[str, str]:
    """Map low-level LLM runtime errors to actionable guidance without stack traces."""
    msg = str(exc).lower()
    if "not found" in msg or "no such file" in msg:
        return (
            "Local language model file is missing",
            "Download qwen2.5-1.5b-instruct-q4_k_m.gguf into the models/ folder using the command in README.md, "
            "then refresh this page. Search results can still be inspected without the model.",
        )
    if "0xc000001d" in msg or "illegal instruction" in msg:
        return (
            "Local runtime incompatible with this CPU",
            "The installed llama-cpp-python wheel appears to use CPU instructions not supported here. "
            "Reinstall a compatible CPU build (for example, llama-cpp-python==0.3.19 on Windows x64) and restart the app.",
        )
    return (
        "Could not start the local language model",
        "Confirm models/qwen2.5-1.5b-instruct-q4_k_m.gguf finished downloading completely and that enough RAM "
        "is free (roughly 3 GB recommended), then restart the app.",
    )
