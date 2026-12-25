

<p align="center">
<img width="1774" height="887" alt="ScholarForge" src="https://github.com/user-attachments/assets/7d2c6a51-d525-44a5-bd34-4767f685c9ec" />
</p>

<h1 align="center">ScholarForge</h1>

<p align="center">
  <strong>Multi-agent AI engine for competitive academic applications.</strong><br>
  Not a letter generator. An orchestration system that reads applicants the way committees do.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/LLM-Anthropic%20Claude-blueviolet" />
  <img src="https://img.shields.io/badge/agents-3%20of%2010%20implemented-orange" />
  <a href="https://github.com/basilfarra/Scholar-Forge/actions/workflows/tests.yml"><img src="https://github.com/basilfarra/Scholar-Forge/actions/workflows/tests.yml/badge.svg" alt="tests" /></a>
  <img src="https://img.shields.io/badge/license-MIT-green" />
  <img src="https://img.shields.io/badge/status-active%20development-yellow" />
</p>

---

## The Problem

Every year, thousands of students apply to international scholarships using AI-generated motivation letters that read identically: *"Since childhood, I have been passionate about..."*

Committees notice. Applications get rejected not because candidates lack merit, but because their documents fail to communicate it. The existing tools — single-prompt generators that produce generic, template-driven text — make this worse, not better.

**ScholarForge takes a fundamentally different approach.**

Instead of generating text from a template, it is designed as a **10-agent orchestration pipeline** that:

- Ingests the applicant's full academic and professional narrative
- Reverse-engineers the scholarship's evaluation rubric
- Selects which parts of the story serve this specific application
- Generates documents against the rubric, not against a template
- Validates every claim against the source profile
- Critiques the output through a simulated hostile reviewer
- Detects and eliminates clichés at the semantic level

The result: documents that are structurally sound, evidence-backed, and difficult to dismiss.

---

## Current Status

ScholarForge is in active development. The input side of the pipeline (the first three agents) is implemented and tested. The generation and validation layers described below are designed but not yet built.

| Component | What it does today | Status |
|-----------|--------------------|--------|
| `BaseAgent` | `execute()` wrapper with retries (exponential backoff; invalid input is not retried), timing and logging | ✅ Implemented · 2 tests |
| Profile Ingestion Agent | Free-text CV or narrative → `ApplicantProfile`, extracted through Anthropic tool use | ✅ Implemented · 8 tests |
| Scholarship Analysis Agent | Scholarship posting URL or pasted text (pages fetched with httpx, cleaned with BeautifulSoup) → `ScholarshipRubric` with eligibility requirements and evaluation criteria | ✅ Implemented · 12 tests |
| Narrative Selection Agent | Profile + rubric (+ CV text) → `NarrativePlan`: a dominant frame and its rationale, evidence aligned to each criterion with a quotation from the CV, criteria without evidence, rejected elements with reasons, document guidance | ✅ Implemented · 11 tests |
| Evidence check | Plain code, no model call: looks for each quotation in the CV, and separates criteria the agent reported as unsupported from criteria it never mentioned | ✅ Implemented · 22 tests |
| Pipeline hand-offs | The real agents chained with only the API client mocked: Profile Ingestion and Scholarship Analysis outputs feed Narrative Selection through typed contracts, and its plan feeds the evidence check | ✅ 3 integration tests |
| Agents 4–10, orchestrator, API, frontend, multi-provider routing | See the design below | 📋 Planned |

All 21 schemas reject unexpected fields (`extra="forbid"`), so malformed model output fails loudly instead of passing silently. The 58 tests mock the Anthropic API, need no key and run automatically on every change. A first live end-to-end run of the three agents is the next milestone.

---

## Does the CV Support the Claim?

The prompt of the Narrative Selection Agent tells the model not to invent facts. Until December 2026, nothing in the code checked whether it obeyed. The agent is now asked to quote the CV word for word, and plain code looks for those words.

Take this fictional CV:

```
B.Sc. in Computer Science, 2023. GPA: 3.9 / 4.0

Research Assistant, NLP Lab, 2022-2023
- Took part in a four-person project on machine translation for Arabic dialects
- Scheduled the training sessions for new lab members
```

`python -m examples.evidence_check_demo` runs the check on a plan written by hand to show each kind of result. It needs no API key:

```
QUOTE FOUND      Academic excellence
    claim   Graduated with a GPA of 3.9 on a 4.0 scale
    quote   "GPA: 3.9 / 4.0"

QUOTE FOUND      Research potential
    claim   Led a project on machine translation for Arabic dialects
    quote   "project on machine translation for Arabic dialects"

QUOTE NOT FOUND  Leadership
    claim   Led the training sessions for new lab members
    quote   "led the training sessions for new lab members"

REPORTED GAP     Community engagement
    reason  The CV mentions no community work.

NOT REPORTED     International outlook
```

- **What it catches:** the leadership claim. The CV says "scheduled", not "led". A simple text search would accept this quotation, because "scheduled" ends in "led"; the check compares whole words.
- **What it separates:** "nothing to report" from "no report". For community engagement, the agent looked and found nothing. For international outlook, it never answered. In a plain list of evidence, both would simply be missing.
- **What it misses:** the research claim. The quotation is real, but the CV says "took part in" and the claim says "led". Tests record this limit, so that "quote found" is never read as "claim confirmed".

**Open question.** Does requiring an exact quotation reduce unsupported evidence without losing valid evidence? I expect it to stop invented evidence, but not inflated evidence. To measure this, I would compare free text, a quotation checked by code, and the same quotation judged by a second agent, on pairs of synthetic CVs that differ only in the applicant's role. This comparison has not been run yet.

---

## How It Works

```
┌─────────────────────────────────────────────────────────────────┐
│                        SCHOLARFORGE PIPELINE                     │
│                                                                  │
│  ┌──────────┐    ┌──────────────┐    ┌───────────────────┐      │
│  │ Applicant │───▶│   Profile    │───▶│    Narrative      │      │
│  │   Story   │    │  Ingestion   │    │    Selection      │      │
│  └──────────┘    │   Agent      │    │    Agent          │      │
│                  └──────────────┘    └────────┬──────────┘      │
│                                               │                  │
│  ┌──────────┐    ┌──────────────┐             │                  │
│  │Scholarship│───▶│  Scholarship │─────────────┘                 │
│  │  Posting  │    │   Analysis   │                               │
│  └──────────┘    │   Agent      │                                │
│                  └──────────────┘                                │
│                                                                  │
│                  ┌──────────────────────────────────┐            │
│                  │     GENERATION LAYER              │            │
│                  │  ┌────────────┐ ┌──────────────┐ │            │
│                  │  │ Motivation │ │ Academic CV  │ │            │
│                  │  │  Letter    │ │  (ATS-Ready) │ │            │
│                  │  └────────────┘ └──────────────┘ │            │
│                  │  ┌────────────┐ ┌──────────────┐ │            │
│                  │  │  Research  │ │  Academic    │ │            │
│                  │  │  Proposal  │ │   Emails     │ │            │
│                  │  └────────────┘ └──────────────┘ │            │
│                  └──────────────────────────────────┘            │
│                                                                  │
│                  ┌──────────────────────────────────┐            │
│                  │     VALIDATION LAYER              │            │
│                  │  ┌────────┐ ┌────────┐ ┌───────┐ │           │
│                  │  │Evidence│ │Cliché  │ │Culture│ │           │
│                  │  │Auditor │ │Detector│ │Adapter│ │           │
│                  │  └────────┘ └────────┘ └───────┘ │           │
│                  │  ┌──────────┐ ┌────────────────┐ │           │
│                  │  │Coherence │ │   Skeptical    │ │           │
│                  │  │Validator │ │   Reviewer     │ │           │
│                  │  └──────────┘ └────────────────┘ │           │
│                  └──────────────────────────────────┘            │
│                                                                  │
│                  ┌──────────────────────────────────┐            │
│                  │     INFRASTRUCTURE                │            │
│                  │  Cost Orchestrator · Telemetry    │            │
│                  │  Multi-Model Routing · Logging    │            │
│                  └──────────────────────────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

> The diagram shows the target design. Implemented today: Profile Ingestion, Scholarship Analysis and Narrative Selection, followed by the evidence check (see [Current Status](#current-status)).

---

## Agents

ScholarForge is designed around **10 specialized agents**, each with a single responsibility. No agent is meant to generate final output alone — every document will pass through ingestion, selection, generation, and validation before it reaches the applicant.

| # | Agent | Role | Input | Output | Status |
|---|-------|------|-------|--------|--------|
| 1 | **Profile Ingestion** | Extracts structured facts from raw applicant narrative | Free-text CV or narrative | `ApplicantProfile` — education, experience, skills, projects, awards | ✅ Implemented |
| 2 | **Scholarship Analysis** | Reverse-engineers evaluation criteria from posting | Scholarship URL or text | `ScholarshipRubric` — eligibility, evaluation criteria (weights where stated), key themes, red flags | ✅ Implemented |
| 3 | **Narrative Selection** | Chooses which story elements serve this application | `ApplicantProfile` + `ScholarshipRubric` + CV text | `NarrativePlan` — aligned evidence, criteria without evidence, rejected elements with reasons | ✅ Implemented |
| 4 | **Document Generators** | Writes against rubric using selected narrative | `NarrativePlan` + `ScholarshipRubric` | Draft documents (ML, CV, RP, Emails) | 📋 Planned |
| 5 | **Evidence Auditor** | Verifies every claim traces to source profile | Generated document + `ApplicantProfile` | Flagged unsubstantiated claims | 📋 Planned |
| 6 | **Cliché Detector** | Identifies template language and overused phrases | Generated document | Cliché report with alternatives | 📋 Planned |
| 7 | **Cultural Register Adapter** | Adjusts tone for institutional/regional norms | Document + target region | Region-adapted document | 📋 Planned |
| 8 | **Coherence Validator** | Ensures cross-document consistency | All generated documents | Contradiction report | 📋 Planned |
| 9 | **Skeptical Reviewer** | Simulates hostile committee member | Final documents | Weakness analysis + rejection risks | 📋 Planned |
| 10 | **Cost Orchestrator** | Routes tasks to optimal model by complexity | All pipeline tasks | Execution log with cost tracking | 📋 Planned |

The evidence check that follows agent 3 is plain code, not an agent, so it is not counted here. It covers the plan; the planned Evidence Auditor will cover the finished documents.

---

## What It Will Generate

> Planned: these outputs depend on the generation and validation agents (4–10), which are designed but not yet built.

### Motivation Letter
- Structured against the scholarship's actual rubric, not a generic template
- Every claim backed by evidence from the applicant's profile
- Hard rules enforced:
  - ❌ No "Since childhood..." / "I have always been passionate..."
  - ❌ No unsubstantiated personality claims
  - ❌ No emotional narratives disconnected from academic merit
  - ❌ No sentences exceeding 30 words
  - ✅ Every paragraph maps to a rubric criterion
  - ✅ Region-appropriate register (German ≠ British ≠ American)
  - ✅ Hook → Trajectory → Fit → Contribution → Ask

### Academic CV (ATS-Ready)
- Optimized for academic ATS systems (distinct from corporate ATS)
- Keyword density calibrated to the target field
- Structure: Education → Research → Publications → Technical → Awards → Service
- No graphics, columns, or icons — pure semantic structure
- Output: LaTeX + Word + PDF from single source
- Includes ATS compatibility score estimate

### Research Proposal
- Field-aware structure (STEM ≠ Humanities ≠ Social Sciences)
- Components: Research Question → Gap Analysis → Methodology → Timeline → Expected Outcomes → Impact
- Methodology validated against program duration
- Detects: overly broad claims, methodology mismatches, impossible timelines

### Academic Emails
- Supervisor inquiry (PhD/Masters)
- Admissions office clarification
- Post-submission follow-up
- Reference request / reminder / thank-you
- Each type: calibrated length, formality level, optimized subject line
- Anti-pattern: prevents over-apologizing (common applicant mistake)

---

## What Makes This Different

Most "AI application tools" are single-prompt wrappers. ScholarForge is architecturally different. The table compares the full design; rubric extraction, narrative selection and the check of quotations in the plan are implemented today, and the remaining rows depend on planned agents.

| Capability | Generic Tools | ScholarForge (design) |
|-----------|--------------|--------------|
| Generation method | Single prompt → output | 10-agent pipeline with validation |
| Rubric awareness | None — uses templates | Reverse-engineers criteria from posting |
| Narrative selection | User picks highlights | Agent selects + justifies + rejects |
| Claim verification | None | Evidence Auditor traces every claim |
| Cliché detection | None | 200+ pattern database + semantic matching |
| Cross-document coherence | None | Coherence Validator across all outputs |
| Cultural adaptation | None | Region-specific register rules |
| Quality assurance | None | Skeptical Reviewer simulates hostile committee |
| Cost optimization | Single model, full price | Multi-model routing by task complexity |
| Observability | None | Full telemetry: latency, cost, token usage per agent |

---

## Tech Stack

| Layer | Technology | Rationale | Status |
|-------|-----------|-----------|--------|
| **Runtime** | Python 3.11+ | Industry standard for AI/ML pipelines | ✅ In use |
| **LLM Provider** | Anthropic Claude (tool use) | Structured extraction without free-text JSON parsing | ✅ In use |
| **Data Contracts** | Pydantic v2 | Typed, strict hand-offs between agents | ✅ In use |
| **Web Input** | httpx · BeautifulSoup | Fetch scholarship pages and reduce them to text | ✅ In use |
| **Testing** | pytest · unittest.mock | Fast, deterministic tests without API calls | ✅ In use |
| **Logging** | Python logging (per-agent timing and retries) → structured JSON | Full pipeline observability | 🟡 Partial |
| **Additional LLM Providers** | OpenAI · Google Gemini | Multi-model orchestration — not locked to one vendor | 📋 Planned |
| **API Framework** | FastAPI | Async-native, auto-documented, type-safe | 📋 Planned |
| **Vector Store** | ChromaDB | Local-first semantic search for cliché detection | 📋 Planned |
| **Frontend** | React + Tailwind CSS | Minimal UI for demo and interaction | 📋 Planned |
| **Database** | SQLite (MVP) → PostgreSQL | Local-first, zero-config for development | 📋 Planned |
| **Document Output** | LaTeX · python-docx · ReportLab | Multi-format generation from single source | 📋 Planned |
| **Deployment** | Railway / Render | Demo-ready with public URLs | 📋 Planned |

---

## Project Structure

Current repository:

```
Scholar-Forge/
├── README.md
├── LICENSE
├── requirements.txt
├── CLAUDE.md                              # Project context for Claude Code sessions
├── .github/workflows/tests.yml            # Runs the tests on every change
├── examples/
│   └── evidence_check_demo.py             # Fictional CV, no API key needed
├── src/
│   ├── agents/
│   │   ├── base_agent.py                  # execute(): retries, timing, logging
│   │   ├── profile_ingestion_agent.py
│   │   ├── scholarship_analysis_agent.py
│   │   └── narrative_selection_agent.py
│   └── pipeline/
│       ├── schemas.py                     # Pydantic contracts between agents
│       └── evidence_check.py              # Quotations and missing criteria, no model call
└── tests/
    ├── test_base_agent.py                 # 2 tests
    ├── test_profile_ingestion_agent.py    # 8 tests
    ├── test_scholarship_analysis_agent.py # 12 tests
    ├── test_narrative_selection_agent.py  # 11 tests
    ├── test_evidence_check.py             # 22 tests
    └── test_pipeline_integration.py       # 3 tests
```

<details>
<summary><strong>Target structure (planned)</strong></summary>

```
scholarforge/
├── README.md
├── LICENSE
├── pyproject.toml
├── .env.example
│
├── src/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application entry
│   ├── config.py                   # Environment and model configuration
│   │
│   ├── agents/                     # Core agent implementations
│   │   ├── __init__.py
│   │   ├── base_agent.py           # Abstract base class for all agents
│   │   ├── profile_ingestion.py    # Raw narrative → structured profile
│   │   ├── scholarship_analysis.py # Posting → rubric extraction
│   │   ├── narrative_selection.py  # Profile + rubric → selected elements
│   │   ├── motivation_letter.py    # Selected narrative → letter draft
│   │   ├── academic_cv.py          # Profile → ATS-optimized CV
│   │   ├── research_proposal.py    # Profile + field → proposal draft
│   │   ├── academic_email.py       # Context → calibrated email
│   │   ├── evidence_auditor.py     # Document → claim verification
│   │   ├── cliche_detector.py      # Document → cliché report
│   │   ├── cultural_adapter.py     # Document + region → adapted output
│   │   ├── coherence_validator.py  # All docs → consistency check
│   │   ├── skeptical_reviewer.py   # Final docs → weakness analysis
│   │   └── cost_orchestrator.py    # Task → optimal model routing
│   │
│   ├── pipeline/                   # Orchestration logic
│   │   ├── __init__.py
│   │   ├── orchestrator.py         # Main pipeline controller
│   │   ├── schemas.py              # Pydantic models for all data flows
│   │   └── prompts/                # System prompts per agent
│   │       ├── profile_ingestion.txt
│   │       ├── scholarship_analysis.txt
│   │       ├── narrative_selection.txt
│   │       ├── motivation_letter.txt
│   │       ├── academic_cv.txt
│   │       ├── research_proposal.txt
│   │       ├── academic_email.txt
│   │       ├── evidence_auditor.txt
│   │       ├── cliche_detector.txt
│   │       ├── cultural_adapter.txt
│   │       ├── coherence_validator.txt
│   │       └── skeptical_reviewer.txt
│   │
│   ├── knowledge/                  # Domain knowledge databases
│   │   ├── cliches.json            # 200+ flagged phrases with categories
│   │   ├── register_rules.json     # Cultural norms per region
│   │   ├── rubric_templates.json   # Common scholarship rubric patterns
│   │   └── ats_keywords.json       # Field-specific keyword databases
│   │
│   ├── providers/                  # LLM provider abstractions
│   │   ├── __init__.py
│   │   ├── base_provider.py
│   │   ├── anthropic_provider.py
│   │   ├── openai_provider.py
│   │   └── google_provider.py
│   │
│   ├── output/                     # Document formatters
│   │   ├── __init__.py
│   │   ├── markdown_formatter.py
│   │   ├── docx_formatter.py
│   │   ├── latex_formatter.py
│   │   └── pdf_formatter.py
│   │
│   └── telemetry/                  # Observability
│       ├── __init__.py
│       ├── logger.py               # Structured event logging
│       ├── cost_tracker.py         # Per-agent cost accounting
│       └── evaluation.py           # Output quality metrics
│
├── frontend/                       # React UI
│   ├── package.json
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   └── pages/
│   └── public/
│
├── tests/                          # Test suite
│   ├── test_agents/
│   ├── test_pipeline/
│   ├── test_providers/
│   └── fixtures/                   # Sample profiles and scholarships
│
├── docs/                           # Extended documentation
│   ├── AGENTS.md                   # Detailed agent specifications
│   ├── ARCHITECTURE.md             # System design decisions
│   ├── PROMPT_ENGINEERING.md       # Prompt design methodology
│   └── EVALUATION.md              # How output quality is measured
│
├── examples/                       # Usage examples
│   ├── sample_profile.json
│   ├── sample_rubric.json
│   └── sample_output/
│
└── assets/                         # Images and diagrams
    └── scholarforge-banner.png
```

</details>

---

## Quick Start

```bash
# Clone
git clone https://github.com/basilfarra/Scholar-Forge.git
cd Scholar-Forge

# Environment (Python 3.11+)
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# Install
pip install -r requirements.txt

# Test: fully mocked, no API key needed
python -m pytest tests/ -v

# See the evidence check on a fictional CV: no API key needed
python -m examples.evidence_check_demo
```

Running the three implemented agents needs an Anthropic API key in `ANTHROPIC_API_KEY`:

```python
from src.agents.profile_ingestion_agent import ProfileIngestionAgent
from src.agents.scholarship_analysis_agent import ScholarshipAnalysisAgent
from src.agents.narrative_selection_agent import NarrativeSelectionAgent
from src.pipeline.evidence_check import check_evidence, format_report

with open("cv.txt", encoding="utf-8") as f:
    cv_text = f.read()

profile = ProfileIngestionAgent().execute(cv_text)
rubric = ScholarshipAnalysisAgent().execute("https://example.org/scholarship-call")  # or the posting text
plan = NarrativeSelectionAgent().execute(profile, rubric, cv_text)

print(plan.model_dump_json(indent=2))
print(format_report(check_evidence(plan, rubric, cv_text)))
```

---

## Planned API

> Not implemented yet. The endpoints below describe the target service.

```http
POST /api/v1/profile/ingest
# Input: raw applicant narrative (text)
# Output: structured profile JSON

POST /api/v1/scholarship/analyze
# Input: scholarship posting (text or URL)
# Output: extracted rubric JSON

POST /api/v1/generate/motivation-letter
# Input: profile_id + rubric_id + target_region
# Output: motivation letter + evidence map + cliché report

POST /api/v1/generate/academic-cv
# Input: profile_id + target_field + format (latex|docx|pdf)
# Output: ATS-optimized CV + compatibility score

POST /api/v1/generate/research-proposal
# Input: profile_id + field + program_duration
# Output: structured proposal + feasibility assessment

POST /api/v1/generate/academic-email
# Input: profile_id + email_type + recipient_context
# Output: calibrated email + subject line

POST /api/v1/review/critique
# Input: document_id
# Output: skeptical review + weakness map + improvement suggestions

POST /api/v1/review/coherence
# Input: list of document_ids
# Output: cross-document consistency report
```

---

## Design Principles

These principles drive the design. Principle 3 is implemented in the Narrative Selection Agent, and the rubric extraction behind principle 1 is in place. Principle 2 has started: quotations in the plan are checked, finished documents are not yet. Principles 4, 5 and 6 depend on planned agents (Cost Orchestrator, Skeptical Reviewer, Cultural Register Adapter).

**1. Rubric-first, not template-first.**
Every document is generated against the scholarship's extracted evaluation criteria. No templates. No "fill in the blanks."

**2. Evidence-backed claims only.**
If a claim in the output cannot be traced to the applicant's profile, it gets flagged before it reaches the applicant.

**3. Honest narrative, not inflated narrative.**
The Narrative Selection Agent explicitly rejects story elements that don't serve the application — and logs why. This prevents the common failure mode of "throwing everything at the wall."

**4. Multi-model cost intelligence.**
Drafts use efficient models. Refinement uses capable models. Critique uses the strongest available. Every token is accounted for.

**5. Critique is not optional.**
Every output passes through the Skeptical Reviewer before it reaches the applicant. The reviewer's job is to find reasons to reject. What survives that pass is worth submitting.

**6. Cultural precision over cultural assumption.**
A motivation letter for a German DAAD scholarship and a British Chevening scholarship should read differently — not because of translation, but because of institutional expectations. The Cultural Register Adapter encodes these differences.

---

## Roadmap

- [x] Project architecture and documentation
- [x] Phase 1: Core agents (Profile Ingestion, Scholarship Analysis, Narrative Selection): implemented, with unit and integration tests on a mocked API; first live end-to-end run pending
- [x] Evidence check on the plan: quotations looked up in the CV, missing criteria reported (December 2026)
- [ ] Comparison on pairs of synthetic CVs (see the [open question](#does-the-cv-support-the-claim))
- [ ] Phase 2: Generation agents (Motivation Letter, Academic CV)
- [ ] Phase 3: Validation layer (Evidence Auditor, Cliché Detector, Skeptical Reviewer)
- [ ] Phase 4: Extended generators (Research Proposal, Academic Email)
- [ ] Phase 5: Cultural Register Adapter + Coherence Validator
- [ ] Phase 6: React frontend + API integration
- [ ] Phase 7: Telemetry dashboard + cost analytics
- [ ] Phase 8: Story Bank Manager (cross-application narrative tracking)
- [ ] Phase 9: Application Diff Tool (multi-scholarship consistency)
- [ ] Phase 10: Evaluator Persona Simulation

---

## Motivation

This project exists because I've done this work manually.

I have supported 46+ applicants with competitive scholarship applications — building research proposals, motivation letters, and academic CVs by orchestrating multiple LLMs (Claude, ChatGPT, Grok) in parallel, comparing outputs, catching hallucinations, and iterating until the result could survive committee scrutiny.

That process taught me two things:
1. The orchestration patterns matter more than the model choice.
2. Most AI writing tools optimize for speed. Committees optimize for substance.

ScholarForge encodes that experience into software.

---

## Contributing

This project is in active development. Issues, suggestions, and pull requests are welcome — especially from anyone who has served on scholarship selection committees or has domain expertise in academic admissions.

---

## License

MIT License. See [`LICENSE`](LICENSE) for details.

---

<p align="center">
  <sub>Built by <a href="https://github.com/basilfarra">Basil Al-Farra</a> · Khan Younis, Gaza</sub>
</p>
