from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class ExtractedDetailsSchema(BaseModel):
    appliance_problem: Optional[str] = None
    address_landmark: Optional[str] = None
    preferred_time_slot: Optional[str] = None
    language: str = "English"
    information_complete: bool = False
    requires_human: bool = False
    urgent: bool = False
    contradiction_detected: bool = False
    do_not_call: bool = False
    ambiguity_reason: Optional[str] = None


class CallStartRequest(BaseModel):
    customer_id: str
    appointment_id: Optional[str] = None


class CallResponseRequest(BaseModel):
    keypad_response: Optional[str] = None
    customer_message: Optional[str] = None
    language_hint: str = "English"


class AgentRunRequest(BaseModel):
    customer_id: str
    appointment_id: Optional[str] = None
    keypad_response: Optional[str] = None
    customer_message: Optional[str] = None
    no_answer: bool = False
    preferred_time_slot: Optional[str] = None


class ScheduleAssignRequest(BaseModel):
    appointment_id: str
    technician_id: str
    time_slot: str


class HandoffResolveRequest(BaseModel):
    resolution_notes: str = Field(..., min_length=3)
    status: str = "RESOLVED"


class RagQueryRequest(BaseModel):
    question: str = Field(..., min_length=2)
    customer_id: Optional[str] = None


class AppointmentPatchRequest(BaseModel):
    status: Optional[str] = None
    time_slot: Optional[str] = None
    appliance_problem: Optional[str] = None


class AgentExecutionSummary(BaseModel):
    execution_id: str
    customer_id: str
    decision: str
    technician_id: Optional[str] = None
    time_slot: Optional[str] = None
    reason: str
    requires_human: bool
    nodes_visited: List[str]
    extracted_details: Dict[str, Any]
