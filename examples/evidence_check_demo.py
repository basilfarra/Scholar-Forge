"""
Evidence check on a fictional applicant. No API key and no model call.

The plan below is written by hand to show each kind of result; it is not model
output. Run it from the repository root:

    python -m examples.evidence_check_demo
"""

from src.pipeline.evidence_check import check_evidence, format_report
from src.pipeline.schemas import (
    EvaluationCriterion, NarrativePlan, RubricAlignment, ScholarshipRubric,
    UnsupportedCriterion,
)

CV_TEXT = """
Layla Haddad
B.Sc. in Computer Science, 2023. GPA: 3.9 / 4.0

Research Assistant, NLP Lab, 2022-2023
- Took part in a four-person project on machine translation for Arabic dialects
- Scheduled the training sessions for new lab members
"""

RUBRIC = ScholarshipRubric(
    scholarship_name="Example Master's Scholarship",
    evaluation_criteria=[
        EvaluationCriterion(criterion="Academic excellence"),
        EvaluationCriterion(criterion="Research potential"),
        EvaluationCriterion(criterion="Leadership"),
        EvaluationCriterion(criterion="Community engagement"),
        EvaluationCriterion(criterion="International outlook"),
    ],
)

PLAN = NarrativePlan(
    dominant_frame="early-career researcher in Arabic NLP",
    frame_rationale="Research potential is the criterion the CV supports best.",
    rubric_alignment=[
        RubricAlignment(
            criterion="Academic excellence",
            evidence="Graduated with a GPA of 3.9 on a 4.0 scale",
            source_quote="GPA: 3.9 / 4.0",
        ),
        RubricAlignment(
            criterion="Research potential",
            evidence="Led a project on machine translation for Arabic dialects",
            source_quote="project on machine translation for Arabic dialects",
        ),
        RubricAlignment(
            criterion="Leadership",
            evidence="Led the training sessions for new lab members",
            source_quote="led the training sessions for new lab members",
        ),
    ],
    unsupported_criteria=[
        UnsupportedCriterion(
            criterion="Community engagement",
            reason="The CV mentions no community work.",
        ),
    ],
)


def main() -> str:
    return format_report(check_evidence(PLAN, RUBRIC, CV_TEXT))


if __name__ == "__main__":
    print(main())
