from app.database.postgres import Base, engine, SessionLocal
from app.models.entities import (
    Customer, Technician, Appointment, WaitingList, TechnicianSchedule, CallResponse, HumanHandoff
)
from app.services.scheduling_service import tomorrow_date


def seed_database(reset: bool = False):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if reset:
            db.query(TechnicianSchedule).delete()
            db.query(CallResponse).delete()
            db.query(HumanHandoff).delete()
            db.query(WaitingList).delete()
            db.query(Appointment).delete()
            db.query(Customer).delete()
            db.query(Technician).delete()
            db.commit()

        if db.query(Technician).count() == 0:
            techs = [
                Technician(id="TECH01", name="Karthik R.", specialty="Washing Machines & Appliances", working_hours="09:00-19:00", is_available=True),
                Technician(id="TECH02", name="Aravind S.", specialty="Refrigerators & HVAC", working_hours="09:00-19:00", is_available=True),
                Technician(id="TECH03", name="Divya M.", specialty="Microwaves & Electrical", working_hours="09:00-19:00", is_available=True),
            ]
            db.add_all(techs)

        tmrw = tomorrow_date()
        if db.query(Customer).count() == 0:
            customers_data = [
                ("CUST001", "Ananya Sharma", "+91-9840110001", "Washing Machine", "Near Chennai Central Railway Station", "English", False, "14:00-16:00", "Loud drum noise"),
                ("CUST002", "Vikram Nair", "+91-9840110002", "Refrigerator", "Near T. Nagar Metro Station", "Hindi", False, "11:00-13:00", "Cooling reduced"),
                ("CUST003", "Priya Krishnan", "+91-9840110003", "Air Conditioner", "Near Guindy Kathipara", "English", False, "09:00-11:00", "Water leakage"),
                ("CUST004", "Rohan Verma", "+91-9840110004", "Microwave Oven", "Near Anna Nagar Roundtana", "English", False, "16:00-18:00", "Turntable stuck"),
                ("CUST005", "Meera Iyer", "+91-9840110005", "Washing Machine", "Near Adyar Signal", "English", False, "14:00-16:00", "Drainage slow"),
                ("CUST006", "Suresh Babu", "+91-9840110006", "Refrigerator", "Near Velachery Phoenix Mall", "Hindi", False, "11:00-13:00", "Door seal loose"),
                ("CUST007", "Kavitha Rao", "+91-9840110007", "Air Conditioner", "Near Tambaram Bus Stand", "English", False, "09:00-11:00", "Low airflow"),
                ("CUST008", "Deepak Menon", "+91-9840110008", "Dishwasher", "Near Mylapore Kapaleeshwarar", "English", False, "16:00-18:00", "Latch error"),
                ("CUST009", "Neha Gupta", "+91-9840110009", "Geyser", "Near Kodambakkam Bridge", "Hindi", False, "09:00-11:00", "Heating delay"),
                ("CUST010", "Harish Patel", "+91-9840110010", "Chimney", "Near Porur Junction", "English", False, "18:00-19:00", "Weak suction"),
            ]
            for idx, (cid, name, phone, app_type, landmark, lang, dnc, slot, prob) in enumerate(customers_data, start=1):
                db.add(Customer(
                    id=cid, name=name, phone=phone, appliance_type=app_type,
                    address_landmark=landmark, preferred_language=lang, do_not_call=dnc
                ))
                db.add(Appointment(
                    id=f"APPT{idx:03d}", customer_id=cid, appointment_date=tmrw,
                    time_slot=slot, appliance_problem=prob, status="PENDING"
                ))

        if db.query(WaitingList).count() == 0:
            wait_customers = [
                ("WAIT001", "CUST011", "Washing Machine", "14:00-16:00", 1),
                ("WAIT002", "CUST012", "Air Conditioner", "09:00-11:00", 2),
                ("WAIT003", "CUST013", "Refrigerator", "11:00-13:00", 3),
                ("WAIT004", "CUST014", "Microwave Oven", "16:00-18:00", 4),
            ]
            extra_names = [
                ("CUST011", "Sanjay Deshmukh", "Washing Machine", "Near Nungambakkam"),
                ("CUST012", "Pooja Nair", "Air Conditioner", "Near Egmore"),
                ("CUST013", "Ajay Kulkarni", "Refrigerator", "Near Royapettah"),
                ("CUST014", "Sneha Joshi", "Microwave Oven", "Near Saidapet"),
            ]
            for cid, name, app_type, landmark in extra_names:
                if not db.query(Customer).filter(Customer.id == cid).first():
                    db.add(Customer(id=cid, name=name, phone="+91-9840220001", appliance_type=app_type, address_landmark=landmark))
            for wid, cid, app_type, slot, prio in wait_customers:
                db.add(WaitingList(id=wid, customer_id=cid, appliance_type=app_type, preferred_slot=slot, priority=prio, status="WAITING"))

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database(reset=True)
    print("Database seeded successfully.")
