import uuid
from typing import TypedDict, Optional, List, Dict, Any
from langgraph.graph import StateGraph, END
from sqlalchemy.orm import Session
from app.models.entities import Customer, Appointment, CallResponse
from app.schemas.contracts import ExtractedDetailsSchema
from app.services.llm_service import llm_service
from app.services.scheduling_service import (
    assign_technician_transactional,
    create_handoff,
    fill_freed_slot_from_waitlist,
)
from app.rag.knowledge_base import rag_service
from app.database.mongo import mongo_store


class AgentState(TypedDict):
    execution_id: str
    customer_id: str
    appointment_id: Optional[str]
    keypad_response: Optional[str]
    customer_message: str
    no_answer: bool
    preferred_time_slot: Optional[str]
    call_status: str
    greeting: str
    extracted: Dict[str, Any]
    rag_result: Optional[Dict[str, Any]]
    decision: str
    technician_id: Optional[str]
    time_slot: Optional[str]
    reason: str
    requires_human: bool
    nodes_visited: List[str]
    error: Optional[str]


EXECUTION_HISTORY: List[Dict[str, Any]] = []


def run_shramii_graph(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    execution_id = f"EXEC-{uuid.uuid4().hex[:8].upper()}"
    state: AgentState = {
        "execution_id": execution_id,
        "customer_id": payload["customer_id"],
        "appointment_id": payload.get("appointment_id"),
        "keypad_response": payload.get("keypad_response"),
        "customer_message": payload.get("customer_message") or "",
        "no_answer": bool(payload.get("no_answer", False)),
        "preferred_time_slot": payload.get("preferred_time_slot"),
        "call_status": "INITIATED",
        "greeting": (
            "Hello! This is the automated assistant from our home appliance repair service. "
            "You have a repair visit scheduled for tomorrow. Please press 1 to confirm your visit, "
            "2 to cancel, or 3 to reschedule."
        ),
        "extracted": {},
        "rag_result": None,
        "decision": "PENDING",
        "technician_id": None,
        "time_slot": None,
        "reason": "",
        "requires_human": False,
        "nodes_visited": [],
        "error": None,
    }

    def load_customer(s: AgentState) -> AgentState:
        s["nodes_visited"].append("load_customer")
        cust = db.query(Customer).filter(Customer.id == s["customer_id"]).first()
        if not cust:
            s["error"] = "Customer not found"
            return s
        appt = (
            db.query(Appointment).filter(Appointment.id == s["appointment_id"]).first()
            if s.get("appointment_id")
            else db.query(Appointment).filter(Appointment.customer_id == cust.id).first()
        )
        if appt:
            s["appointment_id"] = appt.id
            if not s.get("preferred_time_slot"):
                s["preferred_time_slot"] = appt.time_slot
        if cust.do_not_call:
            s["call_status"] = "DO_NOT_CALL"
        return s

    def calling_agent(s: AgentState) -> AgentState:
        s["nodes_visited"].append("calling_agent")
        cust = db.query(Customer).filter(Customer.id == s["customer_id"]).first()
        if cust and cust.do_not_call:
            s["call_status"] = "DO_NOT_CALL"
            return s
        msg_lower = s["customer_message"].lower()
        if "do not call" in msg_lower or "don't call" in msg_lower or "फोन मत करो" in s["customer_message"]:
            if cust:
                cust.do_not_call = True
                db.commit()
            s["call_status"] = "DO_NOT_CALL"
            return s
        if s["no_answer"]:
            s["call_status"] = "NO_ANSWER"
            return s
        kp = s.get("keypad_response")
        if kp == "1":
            s["call_status"] = "CONFIRMED_KEYPAD"
        elif kp == "2":
            s["call_status"] = "CANCELLED_KEYPAD"
        elif kp == "3":
            s["call_status"] = "RESCHEDULE_KEYPAD"
        elif kp is not None:
            s["call_status"] = "INVALID_KEYPAD"
        else:
            s["call_status"] = "TEXT_ONLY"
        return s

    def process_call_response(s: AgentState) -> AgentState:
        s["nodes_visited"].append("process_call_response")
        attempt_count = db.query(CallResponse).filter(CallResponse.customer_id == s["customer_id"]).count() + 1
        rec = CallResponse(
            id=f"CALL-{uuid.uuid4().hex[:8].upper()}",
            customer_id=s["customer_id"],
            appointment_id=s.get("appointment_id"),
            keypad_response=s.get("keypad_response"),
            transcript=s["customer_message"],
            call_status=s["call_status"],
            attempt_number=attempt_count,
        )
        db.add(rec)
        db.commit()
        mongo_store.insert_document("call_transcripts", {
            "execution_id": s["execution_id"],
            "customer_id": s["customer_id"],
            "keypad_response": s.get("keypad_response"),
            "call_status": s["call_status"],
            "transcript": s["customer_message"],
        })
        return s

    def detail_collection_agent(s: AgentState) -> AgentState:
        s["nodes_visited"].append("detail_collection_agent")
        cust = db.query(Customer).filter(Customer.id == s["customer_id"]).first()
        appt = db.query(Appointment).filter(Appointment.id == s.get("appointment_id")).first()
        extracted: ExtractedDetailsSchema = llm_service.extract_details(
            message=s["customer_message"],
            keypad_response=s.get("keypad_response"),
            fallback_landmark=cust.address_landmark if cust else None,
            fallback_problem=appt.appliance_problem if appt else None,
        )
        s["extracted"] = extracted.model_dump()
        if extracted.do_not_call and cust:
            cust.do_not_call = True
            db.commit()
        mongo_store.insert_document("extracted_customer_details", {
            "execution_id": s["execution_id"],
            "customer_id": s["customer_id"],
            "extracted": s["extracted"],
        })
        return s

    def validate_details(s: AgentState) -> AgentState:
        s["nodes_visited"].append("validate_details")
        ext = s.get("extracted", {})
        if ext.get("urgent") or ext.get("contradiction_detected") or ext.get("do_not_call"):
            s["requires_human"] = True
        return s

    def rag_faq_agent(s: AgentState) -> AgentState:
        s["nodes_visited"].append("rag_faq_agent")
        msg = s["customer_message"]
        if "?" in msg or any(k in msg.lower() for k in ["cost", "price", "charge", "policy", "hours"]):
            rag_res = rag_service.query(msg)
            s["rag_result"] = rag_res
            if rag_res.get("requires_human"):
                s["requires_human"] = True
                s["reason"] = rag_res["escalation_reason"]
                mongo_store.insert_document("rag_escalations", {
                    "execution_id": s["execution_id"],
                    "customer_id": s["customer_id"],
                    "question": msg,
                    "reason": rag_res["escalation_reason"],
                })
        return s

    def decision_agent(s: AgentState) -> AgentState:
        s["nodes_visited"].append("decision_agent")
        ext = s.get("extracted", {})
        status = s["call_status"]
        appt = db.query(Appointment).filter(Appointment.id == s.get("appointment_id")).first()

        if status == "DO_NOT_CALL" or ext.get("do_not_call"):
            s["decision"] = "DO_NOT_CALL"
            s["requires_human"] = True
            s["reason"] = "Customer requested Do Not Call; suppressed future automated calls."
        elif ext.get("urgent"):
            s["decision"] = "URGENT"
            s["requires_human"] = True
            s["reason"] = "Hazardous condition detected (e.g., burning smell); escalated to human operator."
        elif status == "NO_ANSWER":
            s["decision"] = "NO_ANSWER"
            s["requires_human"] = False
            s["reason"] = "Customer did not answer; no false confirmation recorded."
        elif status == "INVALID_KEYPAD":
            s["decision"] = "PENDING"
            s["requires_human"] = False
            s["reason"] = f"Invalid keypad input '{s.get('keypad_response')}'; appointment remains unconfirmed."
        elif ext.get("contradiction_detected"):
            s["decision"] = "HUMAN_HANDOFF"
            s["requires_human"] = True
            s["reason"] = "Contradictory response: pressed 1 but stated they will not be home."
        elif s.get("rag_result") and s["rag_result"].get("requires_human"):
            s["decision"] = "HUMAN_HANDOFF"
            s["requires_human"] = True
            s["reason"] = s["rag_result"].get("escalation_reason") or "Unknown pricing/policy question escalated."
        elif ext.get("ambiguity_reason") and "Ambiguous time" in ext["ambiguity_reason"]:
            s["decision"] = "HUMAN_HANDOFF"
            s["requires_human"] = True
            s["reason"] = "Ambiguous preferred time slot requires human clarification."
        elif status == "CANCELLED_KEYPAD":
            s["decision"] = "CANCELLED"
            freed_slot = appt.time_slot if appt else (s.get("preferred_time_slot") or "14:00-16:00")
            if appt:
                appt.status = "CANCELLED"
                db.commit()
            wl = fill_freed_slot_from_waitlist(db, freed_slot)
            s["reason"] = f"Cancelled by customer; freed slot {freed_slot}" + (
                f" and reassigned to waitlist {wl['customer_id']}." if wl else "."
            )
        else:
            s["decision"] = "RESCHEDULED" if status == "RESCHEDULE_KEYPAD" else "CONFIRMED"
            s["time_slot"] = ext.get("preferred_time_slot") or s.get("preferred_time_slot") or "14:00-16:00"
            s["reason"] = "Ready for transactional technician assignment."
        return s

    def technician_scheduler(s: AgentState) -> AgentState:
        s["nodes_visited"].append("technician_scheduler")
        if s["decision"] in {"CONFIRMED", "RESCHEDULED"} and s.get("appointment_id"):
            slot = s.get("time_slot") or "14:00-16:00"
            ok, tech_id, msg = assign_technician_transactional(
                db, appointment_id=s["appointment_id"], technician_id=None, time_slot=slot, source=s["decision"]
            )
            if ok:
                s["technician_id"] = tech_id
                s["reason"] = msg
            else:
                s["decision"] = "HUMAN_HANDOFF"
                s["requires_human"] = True
                s["reason"] = msg
        return s

    def human_handoff_node(s: AgentState) -> AgentState:
        s["nodes_visited"].append("human_handoff")
        priority = "HIGH" if s["decision"] == "URGENT" else "MEDIUM"
        create_handoff(
            db=db,
            customer_id=s["customer_id"],
            appointment_id=s.get("appointment_id"),
            reason=s["reason"] or "Escalated by LangGraph workflow",
            original_message=s["customer_message"],
            agent_summary=f"Decision={s['decision']}, status={s['call_status']}",
            priority=priority,
        )
        return s

    def save_results(s: AgentState) -> AgentState:
        s["nodes_visited"].append("save_results")
        appt = db.query(Appointment).filter(Appointment.id == s.get("appointment_id")).first()
        if appt and s["decision"] not in {"CANCELLED"}:
            appt.status = s["decision"]
            appt.requires_human = s["requires_human"]
            db.commit()
        record = {
            "execution_id": s["execution_id"],
            "customer_id": s["customer_id"],
            "appointment_id": s.get("appointment_id"),
            "decision": s["decision"],
            "technician_id": s.get("technician_id"),
            "time_slot": s.get("time_slot"),
            "reason": s["reason"],
            "requires_human": s["requires_human"],
            "nodes_visited": list(s["nodes_visited"]),
            "extracted_details": s["extracted"],
        }
        mongo_store.insert_document("agent_decision_logs", record)
        EXECUTION_HISTORY.insert(0, record)
        return s

    def route_after_validation(s: AgentState) -> str:
        if s["call_status"] in {"NO_ANSWER", "INVALID_KEYPAD", "DO_NOT_CALL", "CANCELLED_KEYPAD"}:
            return "decision_agent"
        return "rag_faq_agent"

    def route_after_decision(s: AgentState) -> str:
        if s["requires_human"]:
            return "human_handoff"
        if s["decision"] in {"CONFIRMED", "RESCHEDULED"}:
            return "technician_scheduler"
        return "save_results"

    builder = StateGraph(AgentState)
    builder.add_node("load_customer", load_customer)
    builder.add_node("calling_agent", calling_agent)
    builder.add_node("process_call_response", process_call_response)
    builder.add_node("detail_collection_agent", detail_collection_agent)
    builder.add_node("validate_details", validate_details)
    builder.add_node("rag_faq_agent", rag_faq_agent)
    builder.add_node("decision_agent", decision_agent)
    builder.add_node("technician_scheduler", technician_scheduler)
    builder.add_node("human_handoff", human_handoff_node)
    builder.add_node("save_results", save_results)

    builder.set_entry_point("load_customer")
    builder.add_edge("load_customer", "calling_agent")
    builder.add_edge("calling_agent", "process_call_response")
    builder.add_edge("process_call_response", "detail_collection_agent")
    builder.add_edge("detail_collection_agent", "validate_details")
    builder.add_conditional_edges("validate_details", route_after_validation)
    builder.add_edge("rag_faq_agent", "decision_agent")
    builder.add_conditional_edges("decision_agent", route_after_decision)
    builder.add_edge("technician_scheduler", "save_results")
    builder.add_edge("human_handoff", "save_results")
    builder.add_edge("save_results", END)

    graph = builder.compile()
    final_state = graph.invoke(state)
    return {
        "execution_id": final_state["execution_id"],
        "customer_id": final_state["customer_id"],
        "appointment_id": final_state.get("appointment_id"),
        "greeting": final_state["greeting"],
        "call_status": final_state["call_status"],
        "decision": final_state["decision"],
        "technician_id": final_state.get("technician_id"),
        "time_slot": final_state.get("time_slot"),
        "reason": final_state["reason"],
        "requires_human": final_state["requires_human"],
        "nodes_visited": final_state["nodes_visited"],
        "extracted_details": final_state["extracted"],
        "rag_result": final_state["rag_result"],
    }
