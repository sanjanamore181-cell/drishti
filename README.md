# DRISHTI — AI Agent Reliability Platform

**See beyond responses. Know what's real.**

DRISHTI is an observability and reliability platform for AI support agents. It helps teams understand whether an agent's conversations and actions are reliable — not just whether they returned a response.

Built for the AgentScope / PS-01 hackathon (Round 2, 26 Dec 2026).

---

## The Problem

A convincing reply does not mean the customer's problem has been solved. AI support agents can:

- Give factually wrong answers with HTTP 200
- Call tools that silently fail (timeout, schema drift, empty payload)
- Drift from their role or tone
- Claim success when the underlying system says otherwise (**misleading success**)

Traditional API monitoring cannot see any of this. DRISHTI makes reliability observable.

---

## Objective Flow: Observe → Diagnose → Improve → Scale

| Stage | What DRISHTI does |
|---|---|
| **Observe** | Ingests conversations, spans, tool calls; trace waterfall with timing and status |
| **Diagnose** | Rule-based failure detection + LLM (Gemini) root-cause analysis with rationale and evidence |
| **Improve** | Business rules, improvement tracking, retesting, regression tests |
| **Scale** | Token/cost analytics, reliability trends by intent, automatic anomaly alerts |

---

## Key Features

### 1. Import Records (CSV / JSON)
Upload client/company conversation data. DRISHTI imports it, detects misleading successes using claim-vs-evidence comparison, and triggers AI analysis in the background.

### 2. Overview Dashboard
Five KPI cards (Total, Successful, Failed, Misleading Success, Inconclusive), outcome distribution donut, success rate over time, top failure categories, recent interactions.

### 3. Interaction Explorer
Searchable, filterable list of all interactions by outcome, failure category, and free-text query.

### 4. Interaction Investigation (7 panels)
1. Customer–Agent Conversation
2. Tool Execution Timeline
3. Actual Tool Result (Evidence)
4. Expected Behaviour (Business Rule)
5. **Claim vs. Reality** — visually shows the mismatch
6. Failure Explanation (AI-generated)
7. Recommended Correction (AI-generated)

Buttons: **Re-analyze with AI** and **Export Report** (downloads a full JSON report).

### 5. Trace Explorer (Waterfall)
Visual timeline of every span in a conversation — LLM calls, tool calls, durations, tokens, statuses. Failed spans are highlighted.

### 6. Reliability Analysis
Success rate, failed/misleading/inconclusive counts, trend line, outcome donut, top failure categories, reliability by intent. Time-range filter (All / 7 / 30 / 90 days).

### 7. Alerts (Anomaly Detection)
Automatic alerts when failure rate, misleading-success rate, or inconclusive rate cross thresholds. Acknowledge and resolve workflows.

### 8. Business Rules
CRUD for rules the agent must follow (e.g. "Verify refund status before confirming completion"). Rules are passed to the AI analyzer to contextualize failures.

### 9. Improvements & Retesting
Track changes (prompt updates, guardrails, knowledge updates), retest them, and see pass rates.

### 10. Cost & Token Analytics
Total cost, cost per conversation, token counts, and cost breakdown by model.

### 11. Export Report
Downloads a structured JSON report for any interaction — summary, conversation, evidence, failure analysis, evaluations, trace.

### 12. Universal File Import (CSV, Excel, JSON, TXT, PDF, DOCX)

Drag-and-drop any file. DRISHTI:
- Parses the file (openpyxl for Excel; pypdf/docx for PDF/DOCX when available; LLM extraction for text-based files)
- Auto-detects column mapping via heuristics + AI fallback (question, answer, context, reference, ID, timestamp)
- Detects misleading success via claim-vs-evidence comparison
- Triggers AI analysis in the background
- Shows an immediate overall accuracy summary

### 13. Accuracy Report

`/accuracy` page shows:
- Overall accuracy %, misleading rate %, failure rate %
- Accuracy by intent (horizontal bar chart)
- Top failure types
- Judge metric scores (correctness, role_consistency, tone, judge_agreement)
- Outcome breakdown

### 14. Multi-LLM Judge Ensemble

Each AI analysis runs twice (temperature 0.1 and 0.35). If both runs agree on outcome and failure category, confidence is boosted to `high`. Disagreement lowers confidence — the system never fabricates a score.

### 15. Batch Re-analysis

`POST /v1/analytics/accuracy/reanalyze-all` re-runs AI analysis on all (or only inconclusive) interactions — useful after updating prompts or rules.

### 16. Trace Explorer (Waterfall)

`/traces` page shows a sequential waterfall of every span in a conversation — LLM calls, tool calls, durations, tokens, statuses. Failed spans are highlighted.
---

## Architecture

```text
AI Support Agent / CSV / JSON Import
        │
        ▼
POST /v1/traces  ◄── OTel-inspired span payload
        │
        ▼
FastAPI Ingestion → SQLite (conversations, spans, messages, failures, evaluations, ...)
        │
        ├──► Rule engine (deterministic failures: timeout, retry, empty, schema drift)
        │
        ├──► AI Analyzer (Gemini) → failure explanation + recommended correction + category
        │
        ├──► Business Rules matching → expected behaviour
        │
        └──► Analytics (reliability, costs, alerts, trends)
                │
                ▼
        Next.js Dashboard (TypeScript + Tailwind + Recharts)