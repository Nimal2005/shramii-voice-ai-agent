from fastapi.testclient import TestClient
from app.main import app
from scripts.seed_db import seed_database

client = TestClient(app)


def setup_module():
    seed_database(reset=True)


def test_case_1_invalid_keypad():
    res = client.post("/api/agents/run", json={"customer_id": "CUST001", "keypad_response": "7", "customer_message": ""})
    assert res.status_code == 200
    data = res.json()
    assert data["call_status"] == "INVALID_KEYPAD"
    assert data["decision"] == "PENDING"


def test_case_2_no_answer():
    res = client.post("/api/agents/run", json={"customer_id": "CUST002", "no_answer": True})
    assert res.status_code == 200
    data = res.json()
    assert data["call_status"] == "NO_ANSWER"
    assert data["decision"] == "NO_ANSWER"


def test_case_3_contradictory_response():
    res = client.post("/api/agents/run", json={
        "customer_id": "CUST003", "keypad_response": "1", "customer_message": "Actually, I will not be home."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["requires_human"] is True
    assert data["decision"] == "HUMAN_HANDOFF"


def test_case_4_ambiguous_time():
    res = client.post("/api/agents/run", json={
        "customer_id": "CUST004", "keypad_response": "3", "customer_message": "Come sometime after lunch, maybe."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["requires_human"] is True
    assert data["decision"] == "HUMAN_HANDOFF"


def test_case_5_occupied_slot_prevention():
    r1 = client.post("/api/schedule/assign", json={"appointment_id": "APPT001", "technician_id": "TECH01", "time_slot": "14:00-16:00"})
    assert r1.status_code == 200
    r2 = client.post("/api/schedule/assign", json={"appointment_id": "APPT005", "technician_id": "TECH01", "time_slot": "14:00-16:00"})
    assert r2.status_code == 409


def test_case_6_burning_smell():
    res = client.post("/api/agents/run", json={
        "customer_id": "CUST006", "keypad_response": "1", "customer_message": "There is a burning smell from the refrigerator."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "URGENT"
    assert data["requires_human"] is True


def test_case_7_unknown_repair_cost():
    res = client.post("/api/agents/run", json={
        "customer_id": "CUST007", "keypad_response": "1", "customer_message": "How much will the repair cost?"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["requires_human"] is True
    assert "exact repair cost" in (data["rag_result"]["answer"]).lower()


def test_case_8_do_not_call():
    res = client.post("/api/agents/run", json={
        "customer_id": "CUST008", "keypad_response": "2", "customer_message": "Do not call me again."
    })
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "DO_NOT_CALL"
    cust = client.get("/api/customers/CUST008").json()
    assert cust["do_not_call"] is True
