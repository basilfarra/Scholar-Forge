"""
Evidence check — plain code that runs after NarrativeSelectionAgent.

The agent's prompt tells the model not to invent facts, but a prompt is a
request, not a guarantee. This module answers two questions without calling a
model:

1. Are the words quoted as evidence really in the CV?
2. Does the plan account for every criterion in the rubric, either with
   evidence or with an open statement that there is none?

The second question separates two cases that look the same when a criterion is
simply missing from a plan: the agent looked and found nothing (REPORTED_GAP),
and the agent never mentioned the criterion (NOT_REPORTED).

Input:  NarrativePlan, ScholarshipRubric, CV text
Output: EvidenceReport

Limits:
- It compares words, not meaning. A real quotation can support a claim that
  goes further than the CV does, and a one-word quotation proves little.
  TestKnownLimits in tests/test_evidence_check.py records both cases.
- When layout makes a match uncertain (a word hyphenated across two lines, for
  example), it reports "not found", so that a person looks.
"""

from __future__ import annotations

import re
import unicodedata

from .schemas import (
    EvidenceCheck, EvidenceReport, EvidenceStatus, NarrativePlan,
    RubricAlignment, ScholarshipRubric,
)


# Curly quotes and long dashes, as word processors and PDFs write them
_TYPOGRAPHY = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-",
})


# ─── Text comparison ──────────────────────────────────────────────────────────

def _normalise(text: str) -> str:
    """Ignore letter case, line breaks and typography. Keep every word."""
    text = unicodedata.normalize("NFKC", text).translate(_TYPOGRAPHY)
    return " ".join(text.split()).casefold()


def quote_in_text(quote: str, text: str) -> bool:
    """
    True if `quote` occurs in `text` as whole words.

    Whole words matter: "led the training sessions" is a substring of
    "scheduled the training sessions", and those are two different claims.
    """
    needle = _normalise(quote).strip(" .,;:'\"")
    if not needle:
        return False
    pattern = rf"(?<!\w){re.escape(needle)}(?!\w)"
    return re.search(pattern, _normalise(text)) is not None


# ─── Check ────────────────────────────────────────────────────────────────────

def _check_alignment(item: RubricAlignment, cv_text: str) -> EvidenceCheck:
    if not item.source_quote or not item.source_quote.strip():
        status = EvidenceStatus.NO_QUOTE
    elif quote_in_text(item.source_quote, cv_text):
        status = EvidenceStatus.QUOTE_FOUND
    else:
        status = EvidenceStatus.QUOTE_NOT_FOUND

    return EvidenceCheck(
        criterion=item.criterion,
        status=status,
        claim=item.evidence,
        source_quote=item.source_quote,
    )


def check_evidence(
    plan: NarrativePlan,
    rubric: ScholarshipRubric,
    cv_text: str,
) -> EvidenceReport:
    """Check `plan` against the CV it quotes and the rubric it answers."""
    checks = [_check_alignment(item, cv_text) for item in plan.rubric_alignment]

    checks += [
        EvidenceCheck(
            criterion=gap.criterion,
            status=EvidenceStatus.REPORTED_GAP,
            reason=gap.reason,
        )
        for gap in plan.unsupported_criteria
    ]

    mentioned = {_normalise(check.criterion) for check in checks}
    checks += [
        EvidenceCheck(criterion=c.criterion, status=EvidenceStatus.NOT_REPORTED)
        for c in rubric.evaluation_criteria
        if _normalise(c.criterion) not in mentioned
    ]

    return EvidenceReport(checks=checks)


# ─── Text view ────────────────────────────────────────────────────────────────

def format_report(report: EvidenceReport) -> str:
    """Plain-text view of a report, for a person deciding what to keep."""
    blocks = []
    for check in report.checks:
        label = check.status.value.replace("_", " ").upper()
        lines = [f"{label:<16} {check.criterion}"]
        if check.claim:
            lines.append(f"    claim   {check.claim}")
        if check.source_quote:
            lines.append(f'    quote   "{check.source_quote}"')
        if check.reason:
            lines.append(f"    reason  {check.reason}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
