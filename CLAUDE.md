# ScholarForge

Multi-agent AI pipeline that automates production of competitive scholarship
application materials (motivation letters, academic CVs, research proposals,
academic emails). Each pipeline stage is a discrete agent with a typed
contract to the next — not a single prompt doing everything.

## Commands

```bash
# Install
pip install -r requirements.txt

# Test — fully mocked, no API key needed
python -m pytest tests/ -v

# Evidence check on a fictional CV — no API key needed
python -m examples.evidence_check_demo

# Windows: use `py`, not `python`, for all of the above
```

## Structure

```
src/
├── agents/                       # one file per agent, all inherit BaseAgent
│   ├── base_agent.py             # retry, telemetry, execute() wrapper
│   ├── profile_ingestion_agent.py
│   ├── scholarship_analysis_agent.py
│   └── narrative_selection_agent.py
└── pipeline/
    ├── schemas.py                # all inter-agent Pydantic contracts
    └── evidence_check.py         # checks a NarrativePlan against the CV and the rubric
examples/evidence_check_demo.py   # fictional CV + hand-written plan
tests/                            # one file per agent, mocked with unittest.mock,
                                  # plus test_evidence_check.py and
                                  # test_pipeline_integration.py (real chain, API mocked)
requirements.txt                  # runtime + test dependencies
.github/workflows/tests.yml       # runs the tests on every push to main and every pull request
```

## Status
- ✅ `ProfileIngestionAgent`, `ScholarshipAnalysisAgent`, `NarrativeSelectionAgent` — built, tested
- ✅ Evidence check — built, tested. Never run on live model output yet
- ✅ 56 tests passing: 53 unit + 3 integration
- 📋 Agents 4–10 — designed, not started

## Architecture rules
(Things a new session can't get from reading one agent file alone.)

- Every agent inherits `BaseAgent`, implements `run()` only. Callers use
  `execute()`, never `run()` directly — it's what adds retry + telemetry.
- Extraction goes through Anthropic `tool_use`. Never free-text JSON parsing.
- Every schema sets `model_config = {"extra": "forbid"}` — reject unexpected
  LLM output rather than silently accept it.
- **Never design a schema field that asks an LLM for an exact structural
  index** (e.g. `work_experience[0].achievements[1]`) via tool_use. Decided
  against this for `NarrativePlan` — it's fragile in practice. Keep evidence
  fields as self-contained text instead.
- Ask the model for a quotation, never trust it: `source_quote` is verified by
  `evidence_check.py`, which must stay free of model calls.
- "No evidence" (`unsupported_criteria`) and "not mentioned" are different
  results. Never merge them.
- The report printed in the README is compared with the demo's real output by a
  test. If the demo changes, update the README.

## Current task
First live end-to-end run of the three agents (needs an API key), then the
comparison on synthetic CV pairs described in the README.

## Boundaries
- No FastAPI, no frontend, no `docs/` scaffolding before the 3-agent
  pipeline (Ingestion → Analysis → Narrative Selection) runs end-to-end.
- This file and the README must never describe something the codebase
  doesn't actually do.

## Verification
After any change: run `python -m pytest tests/ -v`. All tests — including
any new ones for the agent you just touched — must pass before the task
is done.

## Conventions
- English only in code, comments, docstrings, commit messages, and technical
  docs. No Arabic-English mixing in technical content.
- Commits: `feat:` / `test:` / `fix:` prefixes, logically separated, push to
  `origin main`.
