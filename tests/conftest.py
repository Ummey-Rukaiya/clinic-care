from datetime import datetime
from unittest.mock import Mock

import pytest

from app import db
from app.appointments import AppointmentService
from app.billing import BillingService, SdkPaymentAdapter
from app.doctors import DoctorService
from app.events import EventBus
from app.patients import PatientService

NOW = datetime(2026, 12, 1, 8, 0)        # frozen "now" for every test
TOMORROW_10 = datetime(2026, 12, 2, 10, 0)


@pytest.fixture
def conn():
    c = db.connect(":memory:")
    yield c
    c.close()


@pytest.fixture
def patients(conn):
    return PatientService(conn)


@pytest.fixture
def doctors(conn):
    return DoctorService(conn)


@pytest.fixture
def bus():
    return EventBus()


@pytest.fixture
def appointments(conn, patients, doctors, bus):
    return AppointmentService(conn, patients, doctors, bus, clock=lambda: NOW)


@pytest.fixture
def patient(patients):
    return patients.add("Rahim Uddin", "01712345678", 30, email="rahim@example.com")


@pytest.fixture
def doctor(doctors):
    return doctors.add("Farhana Islam", "Cardiology", 1000)


@pytest.fixture
def sdk():
    m = Mock()
    m.make_payment.return_value = {"status": "OK", "txn": "TXN-1"}
    return m


@pytest.fixture
def billing(conn, appointments, patients, doctors, sdk):
    return BillingService(conn, appointments, patients, doctors, SdkPaymentAdapter(sdk))
