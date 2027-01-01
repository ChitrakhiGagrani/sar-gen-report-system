# SAR-GEN
### Evidence-Grounded Suspicious Activity Report Generation System

A research prototype for generating, verifying, and dynamically revising suspicious activity report (SAR) drafts using versioned synthetic financial evidence and optional LLM-assisted claim generation.

**[🚀 Live Application](https://sar-gen.onrender.com/)** | [GitHub Repository](https://github.com/ChitrakhiGagrani/sar-gen-report-system)

## Overview

Financial evidence can change after a report has been drafted. Corrected transaction amounts, voided transactions, and conflicting identity records can make previously generated claims inaccurate or outdated.

SAR-GEN addresses this problem through evidence-grounded report generation, structured claim verification, versioned citations, and dynamic report revision.

## Key Features

- Evidence-grounded report generation
- Python-powered backend hosted on Render
- Optional Google Gemini integration for structured claim generation
- Deterministic verification of model-generated claims
- Dynamic report revision after evidence updates
- Version-controlled evidence citations
- Identity-conflict detection and human-review flags
- Interactive financial evidence dashboard
- 24 paired synthetic financial case studies
- Reproducible evaluation framework
- REST API integration
- Automated testing

## Live Demo

Visit: https://sar-gen.onrender.com/

1. Select a synthetic financial case.
2. Generate the initial report.
3. Apply an evidence update.
4. Compare the revised report and supporting citations.

The public application runs on a hosted Python backend. No local installation or API key is required.

Live Gemini integration is available in the developer version.

## System Architecture

```text
Frontend: HTML, CSS, JavaScript
              |
          REST API
              |
       Python Backend
              |
    +---------+----------+
    |                    |
 Synthetic Evidence   Claim Engine
    |                    |
    +---------+----------+
              |
   Structured Report Claims
              |
    Evidence Verification
              |
     Versioned Citations
              |
      Report Generation
              |
       Dynamic Revision
```

The optional Gemini module generates structured claims, which are validated against the deterministic reference before being accepted.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python |
| Hosted API | FastAPI, Uvicorn |
| Local API | Python HTTP Server |
| LLM Integration | Google Gemini API |
| Data | Synthetic JSON fixtures |
| Evaluation | Python |
| Testing | unittest, Node.js |
| Deployment | Render |
| Version Control | GitHub |

## Research Evaluation — CaseDelta

The experimental framework investigates how report-generation systems respond to changes in underlying evidence.

### Research Question

Can evidence-grounded report generation preserve factual accuracy and citation validity when financial evidence changes?

### Experimental Setup

- 24 paired synthetic cases
- Four structured claims per case
- 96 evaluated revised claims
- Four categories of evidence revision
- Three deterministic comparison strategies

### Experimental Results

| Strategy | Correct Values | Correct Values and Citations | Stale Citations |
|---|---:|---:|---:|
| Freeze Original Draft | 60/96 | 54/96 | 36 |
| Update Values Only | 96/96 | 54/96 | 36 |
| Recompute Current Evidence | 96/96 | 96/96 | 0 |

### Key Observation

Updating reported values alone does not necessarily ensure that the supporting evidence remains valid.

Recomputation from the current evidence snapshot achieved complete value and citation agreement against the references in this synthetic evaluation.

These results are deterministic pilot findings, not a comprehensive LLM benchmark or evidence of real-world fraud detection performance.

## Gemini Integration

The optional Gemini module:

1. Receives a predefined synthetic evidence snapshot.
2. Generates four structured claims.
3. Provides supporting evidence citations.
4. Passes the generated claims through deterministic verification.
5. Accepts verified claims or produces an explicitly labeled deterministic fallback.

An initial live Gemini smoke test matched all four reference claims and citations. Further model experiments are required to assess reliability across cases.

API credentials are kept in environment variables and are never embedded in the public frontend.

## Repository Structure

```text
sar-gen-report-system/
├── index.html
├── engine.py
├── server.py
├── llm.py
├── fixtures.py
├── evaluate.py
├── results.json
├── test_engine.py
├── test_api.py
├── test_llm.py
├── test_frontend.mjs
└── README.md
```

The hosted FastAPI adapter is currently configured through Render's build process. The repository contains the core implementation and local developer API.

## Local Development

Python 3.10 or above is required.

```bash
git clone https://github.com/ChitrakhiGagrani/sar-gen-report-system.git
cd sar-gen-report-system
python server.py
```

Open `http://localhost:8765/` for local development only.

For ordinary public access, use the deployed Render application.

## Running Tests

```bash
python -m unittest -v
```

Run the deterministic research evaluation:

```bash
python evaluate.py
```

Optional frontend integration test:

```bash
node test_frontend.mjs
```

### Validation Status

- 24 repository tests passed.
- Seven additional hosted-service tests passed.
- Frontend integration test passed.
- Public deployment and report revision verified.

## Future Research Directions

- Comparative evaluation of multiple language models
- Evidence-grounded reasoning across complex financial cases
- Larger and independently reviewed synthetic benchmarks
- Hallucination and stale-citation detection
- Multi-step report revision strategies
- Human-in-the-loop verification
- Evaluation of model latency and reliability
- Explainable and trustworthy AI for financial reporting

## Responsible Use

SAR-GEN is an AI-assisted research prototype developed using fictional financial records.

It does not determine criminal activity, perform validated fraud detection, or submit regulatory reports. All generated reports are intended exclusively for research demonstrations and human review.

## Author

**Chitrakshi Gagrani**

B.Tech Computer Science Engineering

Research interests: Artificial Intelligence, Large Language Models, Evidence-Grounded Reasoning, and Trustworthy AI.

[GitHub Profile](https://github.com/ChitrakhiGagrani)
