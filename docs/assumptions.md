# Assumptions

# DRISHTI — Assumptions & Interpretations

## Confirmed requirements (from the problem brief)

- A startup uses an AI support agent that can consult documents and use tools.
- A convincing reply does not always mean the customer's problem was solved.
- Interactions can end with incorrect answers, incomplete actions, or role drift.
- The team must observe the agent, understand unsatisfactory outcomes, and improve behaviour as usage grows.
- Communication style and role consistency matter alongside outcomes, time and operating cost.
- The solution must not reduce every interaction to an unexplained score.
- The system must handle uncertainty when records do not tell the whole story.

## Our interpretations / assumptions

1. **"Unsatisfactory" is operationalized as four outcomes:** successful, failed, misleading success, inconclusive. Misleading success is the key one — the agent claimed success while evidence contradicts it.

2. **Claim vs. Reality is the central diagnostic primitive.** We store `claim` and `actual_evidence` per conversation and compare them at import time and in the AI analyzer.

3. **Tool failures may be silent.** Based on published tool-failure research, we validate tool status, duration, retry count, and payload presence — not just exceptions.

4. **The AI analyzer is not ground truth.** It returns rationale, evidence span IDs, and a confidence value. If the evidence is insufficient, it returns `inconclusive` or `unknown` rather than fabricating a result.

5. **Cost model is approximate.** We use public per-million-token rates for a small set of Gemini models. Production would integrate live provider pricing.

6. **Auth is demo-grade.** Session tokens in SQLite are sufficient for a hackathon; production would use OAuth + RBAC + tenant isolation.

7. **SQLite is used for the hackathon.** Production would migrate to PostgreSQL with partitioning and a columnar store for analytics.

8. **Google sign-in is deferred.** The demo uses email/password and a demo account; the UI shows a Google button as future scope.

9. **CSV/JSON is the primary import format.** Any client/company conversation data can be mapped to the import schema.

10. **Fresh interactions during the event** are expected to arrive either as trace payloads (`POST /v1/traces`) or as CSV/JSON files via `/v1/import`.

## What is explicitly NOT built

- Full prompt optimization or automatic model selection
- Multi-tenant RBAC beyond basic roles
- Real-time WebSocket streaming
- Slack/email alert delivery
- Google OAuth sign-in
- HIPAA/GDPR/DPDP compliance certification

These are documented as future scope rather than silently omitted.