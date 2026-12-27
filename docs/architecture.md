# SHRAMII Architecture

```mermaid
flowchart LR
    UI[React + R3F 3D Command Center] --> API[FastAPI Backend]
    API --> LG[LangGraph State Workflow]
    LG --> A1[Calling Agent]
    LG --> A2[Detail Collection Agent]
    LG --> RAG[RAG FAQ Agent]
    LG --> A3[Decision Agent]
    A3 --> PG[(PostgreSQL + Unique Slot Constraint)]
    LG --> MG[(MongoDB Transcripts & Logs)]
    LG --> HO[Human Handoff Queue]
    LG -.-> LS[LangSmith Traces]
```
