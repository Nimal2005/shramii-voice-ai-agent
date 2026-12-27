# SHRAMII — AI-Powered Voice Agent & Intelligent Repair Scheduling Platform

An AI-powered multi-agent voice/text call-simulation and scheduling platform built for home appliance repair operations. Given **10 tomorrow repair visits**, **3 technicians**, and **4 waiting-list customers** (mock data), SHRAMII automates customer confirmations, extracts **English & Hindi** repair details into structured JSON, answers FAQs using grounded **RAG**, escalates urgent/ambiguous cases to human operators, and builds a conflict-free technician schedule.

---

## Key Features
- **Multi-Agent LangGraph Workflow:** 10-node `StateGraph` connecting **Calling Agent**, **Detail Collection Agent**, **RAG FAQ Agent**, and **Decision Agent** with typed state and conditional routing.
- **Bilingual Detail Extraction (English & Hindi):** Normalizes natural language responses into validated Pydantic JSON (`ExtractedDetailsSchema`) using Gemini (with a deterministic rule-based offline fallback when `GOOGLE_API_KEY` is unset).
- **Grounded RAG Knowledge Base:** Retrieves from `knowledge_base/faq.md` and `knowledge_base/price_list.md`. Unknown pricing questions are escalated to human operators instead of fabricating quotes.
- **Conflict-Free Technician Scheduling:** Prevents double booking via transactional checks and a database-level `UniqueConstraint("technician_id", "schedule_date", "time_slot")`, returning HTTP `409 Conflict` on collisions.
- **Waiting-List Backfill:** Automatically offers freed slots from cancelled appointments to waiting-list customers ordered by priority.
- **Human Handoff Queue:** Escalates urgent hazards (e.g., burning smells), contradictions, ambiguous time preferences, unknown pricing queries, and Do-Not-Call requests.
- **3D Animated Command Center:** React + Vite + Tailwind CSS + Three.js (`@react-three/fiber` / `@react-three/drei`) dashboard with an interactive AI orb, Recharts analytics, Call Simulation, Schedule, Handoff, RAG tester, and Test Results views.
- **LangSmith Observability:** Pre-wired environment variables (`LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, `LANGCHAIN_PROJECT`) for tracing executions.

---

## Tech Stack
| Layer | Technologies |
|---|---|
| **AI & Agents** | Python 3.11+, Google Gemini API, LangChain, LangGraph, LangSmith, Pydantic |
| **RAG** | Grounded chunk retrieval over `knowledge_base/faq.md` & `knowledge_base/price_list.md` |
| **Backend** | FastAPI, SQLAlchemy ORM, Uvicorn, REST APIs |
| **Databases** | PostgreSQL (with SQLite local fallback), MongoDB (with in-memory fallback) |
| **Frontend** | React 18, Vite, Tailwind CSS, Framer Motion, Three.js, React Three Fiber, Drei, Recharts, Lucide React |
| **Testing & DevOps** | pytest, HTTPX, Docker, Docker Compose, `.env` configuration |

---

## System Architecture & Flowchart

```mermaid
flowchart TD
    UI["React + R3F 3D Command Center<br/>(localhost:5173)"] -->|REST API| API["FastAPI Backend<br/>(localhost:8000)"]
    API --> LC["1. load_customer<br/>(PostgreSQL / SQLite)"]
    LC --> CA["2. calling_agent<br/>(Keypad 1/2/3/7, No Answer, DNC)"]
    CA --> PC["3. process_call_response<br/>(Call Log + MongoDB Transcript)"]
    PC --> DC["4. detail_collection_agent<br/>(EN/HI Extraction + Gemini/Fallback)"]
    DC --> VD["5. validate_details<br/>(Urgent / Contradiction / DNC Check)"]

    VD -->|NO_ANSWER / INVALID / DNC / CANCELLED| DA["7. decision_agent"]
    VD -->|CONFIRMED / RESCHEDULED / TEXT| RAG["6. rag_faq_agent<br/>(FAQ & Price List KB)"]
    RAG --> DA

    DA -->|requires_human = true| HO["9. human_handoff<br/>(Escalation Queue)"]
    DA -->|CONFIRMED / RESCHEDULED| TS["8. technician_scheduler<br/>(Unique Slot Constraint + Waitlist)"]
    DA -->|CANCELLED| SR["10. save_results<br/>(Waitlist Backfill + Logs)"]

    TS --> SR
    HO --> SR
    SR --> DB1[("PostgreSQL<br/>Schedules & Statuses")]
    SR --> DB2[("MongoDB<br/>Logs & JSON")]
    SR -.-> LS["LangSmith<br/>Execution Traces"]
