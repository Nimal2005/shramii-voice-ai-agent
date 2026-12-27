from datetime import date, timedelta, datetime, timezone
from typing import Optional, Tuple, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models.entities import (
    Customer, Technician, Appointment, WaitingList, TechnicianSchedule, HumanHandoff
)

STANDARD_SLOTS = ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00", "18:00-19:00"]


def tomorrow_date() -> date:
    return date.today() + timedelta(days=1)


def create_handoff(
    db: Session,
    customer_id: str,
    appointment_id: Optional[str],
    reason: str,
    original_message: str,
    agent_summary: str,
    priority: str = "MEDIUM",
) -> HumanHandoff:
    handoff_id = f"HO-{customer_id}-{int(datetime.now(timezone.utc).timestamp() * 1000) % 100000}"
    ho = HumanHandoff(
        id=handoff_id,
        customer_id=customer_id,
        appointment_id=appointment_id,
        reason=reason,
        original_message=original_message,
        agent_summary=agent_summary,
        priority=priority,
        status="OPEN",
    )
    db.add(ho)
    db.commit()
    db.refresh(ho)
    return ho


def assign_technician_transactional(
    db: Session,
    appointment_id: str,
    technician_id: Optional[str],
    time_slot: str,
    source: str = "CONFIRMED",
    schedule_date: Optional[date] = None,
) -> Tuple[bool, Optional[str], str]:
    target_date = schedule_date or tomorrow_date()
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        return False, None, "Appointment not found."

    techs = (
        db.query(Technician).filter(Technician.id == technician_id).all()
        if technician_id
        else db.query(Technician).filter(Technician.is_available == True).all()
    )
    if not techs:
        return False, None, "No matching technician available."

    for tech in techs:
        conflict = (
            db.query(TechnicianSchedule)
            .filter(
                TechnicianSchedule.technician_id == tech.id,
                TechnicianSchedule.schedule_date == target_date,
                TechnicianSchedule.time_slot == time_slot,
                TechnicianSchedule.appointment_id != appointment_id,
            )
            .first()
        )
        if conflict:
            continue

        try:
            existing = db.query(TechnicianSchedule).filter(TechnicianSchedule.appointment_id == appointment_id).first()
            if existing:
                existing.technician_id = tech.id
                existing.time_slot = time_slot
                existing.source = source
            else:
                sched = TechnicianSchedule(
                    id=f"SCH-{appointment_id}-{tech.id}",
                    technician_id=tech.id,
                    appointment_id=appointment_id,
                    customer_id=appt.customer_id,
                    schedule_date=target_date,
                    time_slot=time_slot,
                    source=source,
                )
                db.add(sched)
            appt.time_slot = time_slot
            appt.status = "WAITLIST_ASSIGNED" if source == "WAITLIST_ASSIGNED" else "CONFIRMED"
            db.commit()
            return True, tech.id, f"Assigned to {tech.name} for {time_slot} without conflict."
        except IntegrityError:
            db.rollback()
            continue

    alternative_slots = [s for s in STANDARD_SLOTS if s != time_slot]
    return False, None, f"Slot {time_slot} is occupied. Alternative slots: {', '.join(alternative_slots[:2])}."


def fill_freed_slot_from_waitlist(db: Session, freed_slot: str) -> Optional[Dict[str, Any]]:
    wait_entry = (
        db.query(WaitingList)
        .filter(WaitingList.status == "WAITING")
        .order_by(WaitingList.priority.asc(), WaitingList.created_at.asc())
        .first()
    )
    if not wait_entry:
        return None
    appt = db.query(Appointment).filter(Appointment.customer_id == wait_entry.customer_id).first()
    if not appt:
        appt = Appointment(
            id=f"APPT-WL-{wait_entry.customer_id}",
            customer_id=wait_entry.customer_id,
            appointment_date=tomorrow_date(),
            time_slot=freed_slot,
            appliance_problem=f"{wait_entry.appliance_type} repair (from waitlist)",
            status="PENDING",
        )
        db.add(appt)
        db.flush()
    ok, tech_id, msg = assign_technician_transactional(
        db, appointment_id=appt.id, technician_id=None, time_slot=freed_slot, source="WAITLIST_ASSIGNED"
    )
    if ok:
        wait_entry.status = "ASSIGNED"
        db.commit()
        return {"customer_id": wait_entry.customer_id, "technician_id": tech_id, "time_slot": freed_slot, "reason": msg}
    return None
