# DRISHTI — Architecture

## High-level diagram

```mermaid
flowchart TB
    A[AI Support Agent] -->|POST /v1/traces| B[FastAPI Ingestion]
    C[CSV / JSON Import] -->|POST /v1/import| B
    B --> D[(SQLite)]
    D --> E[Rule Engine]
    D --> F[AI Analyzer - Gemini]
    D --> G[Business Rules]
    E --> H[Failures]
    F --> I[Explanations + Corrections]
    G --> J[Expected Behaviour]
    H --> K[Reliability Analytics]
    I --> K
    J --> K
    K --> L[Alerts]
    D --> M[Cost Analytics]
    K --> N[Next.js Dashboard]
    M --> N
    L --> N
    D --> O[Trace Waterfall]
    O --> N