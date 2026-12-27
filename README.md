<<<<<<< HEAD
# SHRAMII — AI-Powered Voice Agent & Intelligent Repair Scheduling Platform

## Overview
Full-stack multi-agent AI platform built for the Shramii AI/ML Intern Assignment. Combines **LangGraph**, **LangChain**, **Gemini**, **RAG**, **PostgreSQL**, **MongoDB**, **LangSmith**, **FastAPI**, and a **3D React + Three.js Command Center**.

## Database Design Decisions
- **PostgreSQL**: Relational integrity, foreign keys, and `UniqueConstraint("technician_id", "schedule_date", "time_slot")` to prevent double booking.
- **MongoDB**: Flexible transcripts, Hindi/English raw inputs, extracted JSON, and agent decision logs.

## Required SQL Query (Tomorrow's Technician Schedule)
```sql
SELECT t.id AS technician_id, t.name, ts.time_slot, ts.appointment_id, ts.customer_id, ts.source
FROM technician_schedule ts
JOIN technicians t ON t.id = ts.technician_id
WHERE ts.schedule_date = CURRENT_DATE + INTERVAL '1 day'
ORDER BY t.id, ts.time_slot;
```

## Required MongoDB Query (Human Intervention Cases)
```javascript
db.agent_decision_logs.find({
  $or: [
    { requires_human: true },
    { decision: { $in: ["HUMAN_HANDOFF", "URGENT", "DO_NOT_CALL"] } }
  ]
}).sort({ timestamp: -1 });
```

## Local Execution
```bash
# 1. Docker Compose
cp .env.example .env
docker compose up --build

# 2. Backend (without Docker)
cd backend && pip install -r requirements.txt && python scripts/seed_db.py && uvicorn app.main:app --reload

# 3. Frontend (without Docker)
cd frontend && npm install && npm run dev

# 4. Run 8 Mandatory Tests
cd backend && pytest -v
```
=======
# shramii-voice-ai-agent
LangGraph + FastAPI + 3D React multi-agent voice AI &amp; scheduling platform for home appliance repairs—bilingual (EN/HI) extraction, RAG escalation, conflict-safe technician booking, and 8/8 verified test cases.
>>>>>>> 4d695c00b341ad10af5e8ad774d38de712b6d32c
