"""
Tests for the evidence check. No model and no API client involved.
Run: python -m pytest tests/test_evidence_check.py -v
"""
from pathlib import Path

import pytest

from examples import evidence_check_demo
from src.pipeline.evidence_check import check_evidence, format_report, quote_in_text
from src.pipeline.schemas import (
    EvaluationCriterion, EvidenceStatus, NarrativePlan, RubricAlignment,
    ScholarshipRubric, UnsupportedCriterion,
)

CV = """
Research Assistant, NLP Lab, 2022-2023
- Took part in a four-person project on machine
  translation for Arabic dialects
- Scheduled the training sessions for new lab members
- Received the dean\u2019s award \u2013 top 5% of the class
"""


def _check(criteria, alignment=(), gaps=()):
    """Run the check on a minimal rubric and plan; return its list of results."""
    rubric = ScholarshipRubric(
        scholarship_name="Test",
        evaluation_criteria=[EvaluationCriterion(criterion=c) for c in criteria],
    )
    plan = NarrativePlan(
        dominant_frame="frame",
        frame_rationale="rationale",
        rubric_alignment=[RubricAlignment(**item) for item in alignment],
        unsupported_criteria=[UnsupportedCriterion(**item) for item in gaps],
    )
    return check_evidence(plan, rubric, CV).checks


class TestQuoteInText:
    def test_exact_words_are_found(self):
        assert quote_in_text("a four-person project", CV)

    def test_line_break_inside_the_quote_is_ignored(self):
        assert quote_in_text("project on machine translation for Arabic dialects", CV)

    def test_letter_case_and_final_period_are_ignored(self):
        assert quote_in_text("took part in a four-person project.", CV)

    def test_curly_quotes_and_long_dashes_are_ignored(self):
        assert quote_in_text("the dean's award - top 5% of the class", CV)

    def test_invented_words_are_not_found(self):
        assert not quote_in_text("published two papers", CV)

    def test_paraphrase_is_not_found(self):
        assert not quote_in_text("participated in a four-person project", CV)

    def test_quote_must_match_whole_words(self):
        # A plain substring search accepts this one: "scheduled" ends in "led".
        quote = "led the training sessions"
        assert quote in CV.lower()
        assert not quote_in_text(quote, CV)

    @pytest.mark.parametrize("empty", ["", "   ", "..."])
    def test_empty_quote_is_not_found(self, empty):
        assert not quote_in_text(empty, CV)


class TestCheckEvidence:
    ALIGNED = {"criterion": "Research", "evidence": "Worked on machine translation"}

    def test_real_quote(self):
        [check] = _check(
            ["Research"], [{**self.ALIGNED, "source_quote": "a four-person project"}]
        )
        assert check.status is EvidenceStatus.QUOTE_FOUND
        assert check.claim == "Worked on machine translation"

    def test_invented_quote(self):
        [check] = _check(
            ["Research"], [{**self.ALIGNED, "source_quote": "published two papers"}]
        )
        assert check.status is EvidenceStatus.QUOTE_NOT_FOUND

    @pytest.mark.parametrize("quote", [None, "", "  "])
    def test_evidence_without_a_quote(self, quote):
        [check] = _check(["Research"], [{**self.ALIGNED, "source_quote": quote}])
        assert check.status is EvidenceStatus.NO_QUOTE

    def test_reported_gap_differs_from_silence(self):
        """'Nothing to report' and 'no report' must not look the same."""
        _, gap, silence = _check(
            ["Research", "Community work", "Leadership"],
            [{**self.ALIGNED, "source_quote": "a four-person project"}],
            [{"criterion": "Community work", "reason": "Not mentioned in the CV."}],
        )
        assert (gap.criterion, gap.status) == (
            "Community work", EvidenceStatus.REPORTED_GAP
        )
        assert gap.reason == "Not mentioned in the CV."
        assert (silence.criterion, silence.status) == (
            "Leadership", EvidenceStatus.NOT_REPORTED
        )

    def test_criterion_name_matches_despite_case_and_spacing(self):
        checks = _check(
            ["Research  Potential"],
            [{**self.ALIGNED, "criterion": "research potential"}],
        )
        assert len(checks) == 1

    def test_reworded_criterion_leaves_the_original_unreported(self):
        checks = _check(
            ["Research potential"],
            [{**self.ALIGNED, "criterion": "Ability to do research"}],
        )
        assert [c.status for c in checks] == [
            EvidenceStatus.NO_QUOTE, EvidenceStatus.NOT_REPORTED
        ]


class TestKnownLimits:
    """
    These tests pass on purpose. They record what the check cannot see, so that
    "quote found" is never read as "claim confirmed".
    """

    def test_real_quote_can_carry_an_inflated_claim(self):
        # The CV says "Took part in"; the claim says "Led".
        [check] = _check(["Leadership"], [{
            "criterion": "Leadership",
            "evidence": "Led a four-person project",
            "source_quote": "a four-person project",
        }])
        assert check.status is EvidenceStatus.QUOTE_FOUND

    def test_one_word_quote_is_accepted(self):
        [check] = _check(["Leadership"], [{
            "criterion": "Leadership",
            "evidence": "Managed the lab",
            "source_quote": "lab",
        }])
        assert check.status is EvidenceStatus.QUOTE_FOUND


class TestDemo:
    def test_demo_shows_all_but_the_missing_quote_case(self):
        checks = check_evidence(
            evidence_check_demo.PLAN,
            evidence_check_demo.RUBRIC,
            evidence_check_demo.CV_TEXT,
        ).checks
        assert [c.status for c in checks] == [
            EvidenceStatus.QUOTE_FOUND,
            EvidenceStatus.QUOTE_FOUND,
            EvidenceStatus.QUOTE_NOT_FOUND,
            EvidenceStatus.REPORTED_GAP,
            EvidenceStatus.NOT_REPORTED,
        ]

    def test_readme_shows_the_real_output(self):
        readme = Path(__file__).parents[1] / "README.md"
        assert evidence_check_demo.main() in readme.read_text(encoding="utf-8")
