"""API-level tests with the Flask test client. External systems are mocks."""
from datetime import datetime
from unittest.mock import Mock

import pytest

from app import create_app


@pytest.fixture
def mocks():
    sdk = Mock()
    sdk.make_payment.return_value = {"status": "OK", "txn": "TXN-1"}
    return {"email": Mock(), "sms": Mock(), "sdk": sdk}


@pytest.fixture
def client(mocks):
    app = create_app(":memory:", clock=lambda: datetime(2026, 12, 1, 8, 0),
                     email_client=mocks["email"], sms_client=mocks["sms"],
                     payment_sdk=mocks["sdk"])
    return app.test_client()


def _seed(client):
    p = client.post("/api/patients", json={"name": "Rahim", "phone": "01712345678",
                                           "age": 30, "email": "r@example.com"})
    d = client.post("/api/doctors", json={"name": "Farhana", "specialty": "Cardiology",
                                          "fee": 1000})
    return p.get_json()["id"], d.get_json()["id"]


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_home_page_has_booking_form(client):
    html = client.get("/").get_data(as_text=True)
    assert 'id="book-form"' in html


def test_register_and_fetch_patient(client):
    r = client.post("/api/patients", json={"name": "Rahim", "phone": "01712345678",
                                           "age": 30, "email": "r@example.com"})
    assert r.status_code == 201
    assert client.get(f"/api/patients/{r.get_json()['id']}").get_json()["name"] == "Rahim"
    assert len(client.get("/api/patients").get_json()) == 1


def test_bad_patient_returns_400_with_message(client):
    r = client.post("/api/patients", json={"name": "", "phone": "1", "age": 30})
    assert r.status_code == 400 and "error" in r.get_json()


def test_missing_patient_is_404(client):
    assert client.get("/api/patients/42").status_code == 404


def test_malformed_json_is_400_not_500(client):
    r = client.post("/api/patients", data="not json", content_type="application/json")
    assert r.status_code == 400


def test_doctor_filter_and_slots(client):
    _, did = _seed(client)
    assert len(client.get("/api/doctors?specialty=cardiology").get_json()) == 1
    assert client.get("/api/doctors?specialty=skin").get_json() == []
    slots = client.get(f"/api/doctors/{did}/slots?date=2026-12-02").get_json()
    assert len(slots) == 8


def test_slots_need_a_valid_date(client):
    _, did = _seed(client)
    assert client.get(f"/api/doctors/{did}/slots?date=nope").status_code == 400


def test_full_flow_book_complete_invoice_pay_report(client, mocks):
    pid, did = _seed(client)
    r = client.post("/api/appointments", json={"patient_id": pid, "doctor_id": did,
                                               "start": "2026-12-02T10:00"})
    assert r.status_code == 201
    aid = r.get_json()["id"]
    mocks["email"].send_message.assert_called_once()          # observer fired

    assert client.post(f"/api/appointments/{aid}/complete").status_code == 200
    inv = client.post(f"/api/appointments/{aid}/invoice")
    assert inv.status_code == 201 and inv.get_json()["amount"] == 1000.0
    iid = inv.get_json()["id"]

    paid = client.post(f"/api/invoices/{iid}/pay")
    assert paid.get_json()["status"] == "paid"
    assert client.get(f"/api/invoices/{iid}").get_json()["receipt"] == "TXN-1"

    rep = client.get("/api/reports/daily?date=2026-12-02").get_json()
    assert rep["revenue"] == 1000.0 and rep["appointments"]["completed"] == 1


def test_double_booking_is_409(client):
    pid, did = _seed(client)
    body = {"patient_id": pid, "doctor_id": did, "start": "2026-12-02T10:00"}
    assert client.post("/api/appointments", json=body).status_code == 201
    assert client.post("/api/appointments", json=body).status_code == 409


def test_bad_start_format_is_400(client):
    pid, did = _seed(client)
    r = client.post("/api/appointments", json={"patient_id": pid, "doctor_id": did,
                                               "start": "tomorrow"})
    assert r.status_code == 400


def test_cancel_and_list_by_date(client):
    pid, did = _seed(client)
    aid = client.post("/api/appointments", json={
        "patient_id": pid, "doctor_id": did, "start": "2026-12-02T10:00"}).get_json()["id"]
    assert client.post(f"/api/appointments/{aid}/cancel").get_json()["status"] == "cancelled"
    assert len(client.get("/api/appointments?date=2026-12-02").get_json()) == 1
    assert client.get(f"/api/appointments?doctor_id={did}").status_code == 200


def test_payment_failure_is_502(client, mocks):
    pid, did = _seed(client)
    aid = client.post("/api/appointments", json={
        "patient_id": pid, "doctor_id": did, "start": "2026-12-02T10:00"}).get_json()["id"]
    client.post(f"/api/appointments/{aid}/complete")
    iid = client.post(f"/api/appointments/{aid}/invoice").get_json()["id"]
    mocks["sdk"].make_payment.return_value = {"status": "DECLINED"}
    assert client.post(f"/api/invoices/{iid}/pay").status_code == 502
