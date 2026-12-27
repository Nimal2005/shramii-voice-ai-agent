from datetime import datetime, date, timezone
from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.database.postgres import Base


def utcnow():
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(String(32), primary_key=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(32), nullable=False)
    appliance_type = Column(String(80), nullable=False)
    address_landmark = Column(String(255), nullable=True)
    preferred_language = Column(String(20), default="English")
    do_not_call = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=utcnow)

    appointments = relationship("Appointment", back_populates="customer")
    call_responses = relationship("CallResponse", back_populates="customer")
    handoffs = relationship("HumanHandoff", back_populates="customer")


class Technician(Base):
    __tablename__ = "technicians"

    id = Column(String(32), primary_key=True)
    name = Column(String(120), nullable=False)
    specialty = Column(String(100), nullable=False)
    working_hours = Column(String(32), default="09:00-19:00")
    is_available = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=utcnow)

    schedules = relationship("TechnicianSchedule", back_populates="technician")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(String(32), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.id"), nullable=False, index=True)
    appointment_date = Column(Date, nullable=False, index=True)
    time_slot = Column(String(32), nullable=False)
    appliance_problem = Column(Text, nullable=True)
    status = Column(String(32), default="PENDING", index=True)
    requires_human = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    customer = relationship("Customer", back_populates="appointments")
    call_responses = relationship("CallResponse", back_populates="appointment")


class WaitingList(Base):
    __tablename__ = "waiting_list"

    id = Column(String(32), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.id"), nullable=False, index=True)
    appliance_type = Column(String(80), nullable=False)
    preferred_slot = Column(String(32), nullable=False)
    priority = Column(Integer, default=1, index=True)
    status = Column(String(32), default="WAITING")
    created_at = Column(DateTime, default=utcnow)


class CallResponse(Base):
    __tablename__ = "call_responses"

    id = Column(String(48), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.id"), nullable=False, index=True)
    appointment_id = Column(String(32), ForeignKey("appointments.id"), nullable=True, index=True)
    keypad_response = Column(String(16), nullable=True)
    transcript = Column(Text, nullable=True)
    call_status = Column(String(32), nullable=False, index=True)
    attempt_number = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)

    customer = relationship("Customer", back_populates="call_responses")
    appointment = relationship("Appointment", back_populates="call_responses")


class TechnicianSchedule(Base):
    __tablename__ = "technician_schedule"
    __table_args__ = (
        UniqueConstraint("technician_id", "schedule_date", "time_slot", name="uq_tech_date_slot"),
        Index("ix_tech_schedule_date", "schedule_date"),
    )

    id = Column(String(48), primary_key=True)
    technician_id = Column(String(32), ForeignKey("technicians.id"), nullable=False, index=True)
    appointment_id = Column(String(32), ForeignKey("appointments.id"), nullable=False, unique=True)
    customer_id = Column(String(32), ForeignKey("customers.id"), nullable=False)
    schedule_date = Column(Date, nullable=False)
    time_slot = Column(String(32), nullable=False)
    source = Column(String(32), default="CONFIRMED")
    created_at = Column(DateTime, default=utcnow)

    technician = relationship("Technician", back_populates="schedules")


class HumanHandoff(Base):
    __tablename__ = "human_handoffs"

    id = Column(String(48), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.id"), nullable=False, index=True)
    appointment_id = Column(String(32), ForeignKey("appointments.id"), nullable=True)
    reason = Column(String(120), nullable=False)
    original_message = Column(Text, nullable=True)
    agent_summary = Column(Text, nullable=True)
    priority = Column(String(20), default="MEDIUM", index=True)
    status = Column(String(20), default="OPEN", index=True)
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    resolved_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="handoffs")
