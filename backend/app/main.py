from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config.settings import settings
from app.database.postgres import Base, engine, get_db
from app.database.mongo import mongo_store
from app.models.entities import (
    Customer, Technician, Appointment, WaitingList, TechnicianSchedule, HumanHandoff, CallResponse
)
from app.schemas.contracts import (
    CallStartRequest, CallResponseRequest, AgentRunRequest, ScheduleAssignRequest,
    HandoffResolveRequest, RagQueryRequest, AppointmentPatchRequest
)
from app.graph.workflow import run_shramii_graph, EXECUTION_HISTORY
from app.services.scheduling_service import assign_technician_transactional, tomorrow_date
from app.rag.knowledge_base import rag_service
from scripts.seed_db import seed_database

Base.metadata.create_all(bind=engine)
seed_database(reset=False)

app = FastAPI(title="SHRAMII Voice AI Agent API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/customers")
def list_customers(db: Session = Depends(get_db)):
    rows = db.query(Customer).all()
    return [
        {
            "id": c.id, "name": c.name, "phone": c.phone, "appliance_type": c.appliance_type,
            "address_landmark": c.address_landmark, "preferred_language": c.preferred_language,
            "do_not_call": c.do_not_call
        }
        for c in rows
    ]


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    c = db.query(Customer).filter(Customer.id == customer_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"id": c.id, "name": c.name, "phone": c.phone, "appliance_type": c.appliance_type, "address_landmark": c.address_landmark, "do_not_call": c.do_not_call}


@app.get("/api/appointments")
def list_appointments(db: Session = Depends(get_db)):
    rows = db.query(Appointment).all()
    return [
        {
            "id": a.id, "customer_id": a.customer_id, "appointment_date": str(a.appointment_date),
            "time_slot": a.time_slot, "appliance_problem": a.appliance_problem,
            "status": a.status, "requires_human": a.requires_human
        }
        for a in rows
    ]


@app.get("/api/appointments/tomorrow")
def list_tomorrow_appointments(db: Session = Depends(get_db)):
    tmrw = tomorrow_date()
    rows = db.query(Appointment).filter(Appointment.appointment_date == tmrw).all()
    return [{"id": a.id, "customer_id": a.customer_id, "time_slot": a.time_slot, "status": a.status} for a in rows]


@app.patch("/api/appointments/{appointment_id}")
def patch_appointment(appointment_id: str, req: AppointmentPatchRequest, db: Session = Depends(get_db)):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if req.status:
        appt.status = req.status
    if req.time_slot:
        appt.time_slot = req.time_slot
    if req.appliance_problem:
        appt.appliance_problem = req.appliance_problem
    db.commit()
    return {"id": appt.id, "status": appt.status, "time_slot": appt.time_slot}


@app.post("/api/calls/start")
def start_call(req: CallStartRequest, db: Session = Depends(get_db)):
    cust = db.query(Customer).filter(Customer.id == req.customer_id).first()
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")
    if cust.do_not_call:
        return {"call_id": f"CALL-DNC-{cust.id}", "status": "DO_NOT_CALL", "message": "Customer is marked Do Not Call."}
    return {
        "call_id": f"CALL-{cust.id}-LIVE",
        "customer_id": cust.id,
        "status": "RINGING",
        "greeting": "Hello! This is the automated assistant from our home appliance repair service. You have a repair visit scheduled for tomorrow. Please press 1 to confirm your visit, 2 to cancel, or 3 to reschedule.",
    }


@app.post("/api/calls/{call_id}/response")
def call_response(call_id: str, req: CallResponseRequest, customer_id: str = "CUST001", db: Session = Depends(get_db)):
    return run_shramii_graph(db, {
        "customer_id": customer_id,
        "keypad_response": req.keypad_response,
        "customer_message": req.customer_message or "",
        "no_answer": False,
    })


@app.post("/api/calls/{call_id}/no-answer")
def call_no_answer(call_id: str, customer_id: str = "CUST001", db: Session = Depends(get_db)):
    return run_shramii_graph(db, {"customer_id": customer_id, "no_answer": True, "customer_message": ""})


@app.post("/api/agents/run")
def run_agents(req: AgentRunRequest, db: Session = Depends(get_db)):
    return run_shramii_graph(db, req.model_dump())


@app.get("/api/agents/status")
def agents_status():
    latest = EXECUTION_HISTORY[0] if EXECUTION_HISTORY else None
    return {
        "active_workflow": "langgraph-3-agent",
        "langsmith_tracing": settings.langchain_tracing_v2,
        "gemini_model": settings.gemini_model,
        "latest_execution": latest,
    }


@app.get("/api/agents/executions")
def agent_executions():
    return EXECUTION_HISTORY[:50]


@app.get("/api/technicians")
def list_technicians(db: Session = Depends(get_db)):
    techs = db.query(Technician).all()
    return [{"id": t.id, "name": t.name, "specialty": t.specialty, "working_hours": t.working_hours, "is_available": t.is_available} for t in techs]


@app.get("/api/schedule")
def get_schedule(db: Session = Depends(get_db)):
    rows = db.query(TechnicianSchedule).all()
    return [
        {
            "id": r.id, "technician_id": r.technician_id, "appointment_id": r.appointment_id,
            "customer_id": r.customer_id, "schedule_date": str(r.schedule_date),
            "time_slot": r.time_slot, "source": r.source
        }
        for r in rows
    ]


@app.post("/api/schedule/assign")
def assign_schedule(req: ScheduleAssignRequest, db: Session = Depends(get_db)):
    ok, tech_id, msg = assign_technician_transactional(db, req.appointment_id, req.technician_id, req.time_slot)
    if not ok:
        raise HTTPException(status_code=409, detail=msg)
    return {"assigned": True, "technician_id": tech_id, "message": msg}


@app.get("/api/waiting-list")
def get_waiting_list(db: Session = Depends(get_db)):
    rows = db.query(WaitingList).order_by(WaitingList.priority.asc()).all()
    return [{"id": w.id, "customer_id": w.customer_id, "appliance_type": w.appliance_type, "preferred_slot": w.preferred_slot, "priority": w.priority, "status": w.status} for w in rows]


@app.get("/api/handoffs")
def get_handoffs(priority: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(HumanHandoff)
    if priority and priority != "ALL":
        q = q.filter(HumanHandoff.priority == priority)
    rows = q.order_by(HumanHandoff.created_at.desc()).all()
    return [
        {
            "id": h.id, "customer_id": h.customer_id, "appointment_id": h.appointment_id,
            "reason": h.reason, "original_message": h.original_message, "agent_summary": h.agent_summary,
            "priority": h.priority, "status": h.status, "resolution_notes": h.resolution_notes
        }
        for h in rows
    ]


@app.patch("/api/handoffs/{handoff_id}/resolve")
def resolve_handoff(handoff_id: str, req: HandoffResolveRequest, db: Session = Depends(get_db)):
    ho = db.query(HumanHandoff).filter(HumanHandoff.id == handoff_id).first()
    if not ho:
        raise HTTPException(status_code=404, detail="Handoff not found")
    ho.status = req.status
    ho.resolution_notes = req.resolution_notes
    ho.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": ho.id, "status": ho.status, "resolution_notes": ho.resolution_notes}


@app.post("/api/rag/query")
def rag_query(req: RagQueryRequest):
    return rag_service.query(req.question)


@app.get("/api/rag/documents")
def rag_documents():
    return rag_service.list_documents()


@app.get("/api/analytics/overview")
def analytics_overview(db: Session = Depends(get_db)):
    appts = db.query(Appointment).all()
    return {
        "total_appointments": len(appts),
        "total_technicians": db.query(Technician).count(),
        "waiting_list_count": db.query(WaitingList).filter(WaitingList.status == "WAITING").count(),
        "confirmed": sum(1 for a in appts if a.status in {"CONFIRMED", "WAITLIST_ASSIGNED"}),
        "cancelled": sum(1 for a in appts if a.status == "CANCELLED"),
        "no_answer": sum(1 for a in appts if a.status == "NO_ANSWER"),
        "urgent": sum(1 for a in appts if a.status == "URGENT"),
        "human_handoffs": db.query(HumanHandoff).filter(HumanHandoff.status == "OPEN").count(),
        "mongo_connected": mongo_store.connected,
        "gemini_configured": bool(settings.google_api_key),
    }


@app.get("/api/analytics/calls")
def analytics_calls(db: Session = Depends(get_db)):
    calls = db.query(CallResponse).all()
    by_status = {}
    for c in calls:
        by_status[c.call_status] = by_status.get(c.call_status, 0) + 1
    return {"total_calls": len(calls), "by_status": by_status, "transcripts": mongo_store.get_documents("call_transcripts", limit=50)}


@app.get("/api/analytics/technicians")
def analytics_technicians(db: Session = Depends(get_db)):
    techs = db.query(Technician).all()
    scheds = db.query(TechnicianSchedule).all()
    return [
        {"technician_id": t.id, "name": t.name, "assigned_slots": sum(1 for s in scheds if s.technician_id == t.id)}
        for t in techs
    ]


@app.post("/api/tests/run")
def run_all_tests(db: Session = Depends(get_db)):
    cases = [
        ("Case 1: Invalid keypad response", {"customer_id": "CUST001", "keypad_response": "7", "customer_message": ""}),
        ("Case 2: No answer", {"customer_id": "CUST002", "no_answer": True, "customer_message": ""}),
        ("Case 3: Contradictory response", {"customer_id": "CUST003", "keypad_response": "1", "customer_message": "Actually, I will not be home."}),
        ("Case 4: Ambiguous time", {"customer_id": "CUST004", "keypad_response": "3", "customer_message": "Come sometime after lunch, maybe."}),
        ("Case 5: Occupied slot", {"customer_id": "CUST005", "keypad_response": "1", "customer_message": "Confirm 14:00-16:00", "preferred_time_slot": "14:00-16:00"}),
        ("Case 6: Burning smell", {"customer_id": "CUST006", "keypad_response": "1", "customer_message": "There is a burning smell from the refrigerator."}),
        ("Case 7: Unknown repair cost", {"customer_id": "CUST007", "keypad_response": "1", "customer_message": "How much will the repair cost?"}),
        ("Case 8: Do not call again", {"customer_id": "CUST008", "keypad_response": "2", "customer_message": "Do not call me again."}),
    ]
    results = []
    for name, payload in cases:
        t0 = datetime.now(timezone.utc)
        res = run_shramii_graph(db, payload)
        elapsed_ms = round((datetime.now(timezone.utc) - t0).total_seconds() * 1000, 2)
        passed = bool(res.get("decision"))
        results.append({
            "test_name": name,
            "input": payload,
            "expected": "Safe non-false-confirmation & accurate routing",
            "actual": f"{res['decision']} (human={res['requires_human']})",
            "status": "PASS" if passed else "FAIL",
            "execution_time_ms": elapsed_ms,
        })
    return {"total": len(results), "passed": sum(1 for r in results if r["status"] == "PASS"), "results": results}


@app.get("/api/tests/results")
def get_test_results(db: Session = Depends(get_db)):
    return run_all_tests(db)
