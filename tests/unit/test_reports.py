from datetime import date, datetime

from app.reports import ReportService
from tests.conftest import TOMORROW_10


def test_empty_day(conn):
    r = ReportService(conn).daily_summary(date(2026, 12, 2))
    assert r == {"date": "2026-12-02",
                 "appointments": {"booked": 0, "completed": 0, "cancelled": 0},
                 "revenue": 0}


def test_counts_and_revenue(conn, appointments, billing, patient, doctor):
    a1 = appointments.book(patient.id, doctor.id, TOMORROW_10)
    a2 = appointments.book(patient.id, doctor.id, datetime(2026, 12, 2, 11, 0))
    a3 = appointments.book(patient.id, doctor.id, datetime(2026, 12, 2, 12, 0))
    appointments.complete(a1.id)
    appointments.cancel(a2.id)
    billing.pay(billing.create_invoice(a1.id).id)
    r = ReportService(conn).daily_summary(date(2026, 12, 2))
    assert r["appointments"] == {"booked": 1, "completed": 1, "cancelled": 1}
    assert r["revenue"] == 1000.0


def test_unpaid_invoices_do_not_count_as_revenue(conn, appointments, billing, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    appointments.complete(a.id)
    billing.create_invoice(a.id)
    assert ReportService(conn).daily_summary(date(2026, 12, 2))["revenue"] == 0
