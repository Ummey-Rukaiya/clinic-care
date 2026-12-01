from datetime import date, datetime
from unittest.mock import Mock

import pytest

from app.errors import ConflictError, NotFoundError, ValidationError
from tests.conftest import NOW, TOMORROW_10


def test_book_success(appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    assert a.status == "booked"
    assert appointments.get(a.id).start == TOMORROW_10


def test_book_unknown_patient_or_doctor(appointments, patient, doctor):
    with pytest.raises(NotFoundError):
        appointments.book(99, doctor.id, TOMORROW_10)
    with pytest.raises(NotFoundError):
        appointments.book(patient.id, 99, TOMORROW_10)


def test_cannot_book_in_the_past(appointments, patient, doctor):
    with pytest.raises(ValidationError):
        appointments.book(patient.id, doctor.id, datetime(2026, 11, 30, 10, 0))


def test_cannot_book_exactly_now(appointments, patient, doctor):
    with pytest.raises(ValidationError):
        appointments.book(patient.id, doctor.id, NOW)


def test_must_start_on_the_hour(appointments, patient, doctor):
    with pytest.raises(ValidationError):
        appointments.book(patient.id, doctor.id, datetime(2026, 12, 2, 10, 30))


@pytest.mark.parametrize("hour", [8, 17, 23])
def test_must_be_inside_working_hours(appointments, patient, doctor, hour):
    with pytest.raises(ValidationError):
        appointments.book(patient.id, doctor.id, datetime(2026, 12, 2, hour, 0))


def test_last_slot_of_the_day_is_allowed(appointments, patient, doctor):
    assert appointments.book(patient.id, doctor.id, datetime(2026, 12, 2, 16, 0))


def test_double_booking_is_rejected(appointments, patients, patient, doctor):
    other = patients.add("Karim", "01812345678", 40, preferred_channel="sms")
    appointments.book(patient.id, doctor.id, TOMORROW_10)
    with pytest.raises(ConflictError):
        appointments.book(other.id, doctor.id, TOMORROW_10)


def test_cancelled_slot_can_be_rebooked(appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    appointments.cancel(a.id)
    assert appointments.book(patient.id, doctor.id, TOMORROW_10).id != a.id


def test_cancel_twice_is_a_conflict(appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    appointments.cancel(a.id)
    with pytest.raises(ConflictError):
        appointments.cancel(a.id)


def test_complete_then_cancel_is_a_conflict(appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    appointments.complete(a.id)
    with pytest.raises(ConflictError):
        appointments.cancel(a.id)


def test_get_missing_appointment(appointments):
    with pytest.raises(NotFoundError):
        appointments.get(5)


def test_free_slots_excludes_taken_and_past(appointments, patient, doctor):
    appointments.book(patient.id, doctor.id, TOMORROW_10)
    slots = appointments.free_slots(doctor.id, date(2026, 12, 2))
    assert datetime(2026, 12, 2, 10, 0) not in slots
    assert datetime(2026, 12, 2, 9, 0) in slots
    assert len(slots) == 7      # 9..16 is 8 slots, minus the booked one


def test_free_slots_today_skips_hours_already_gone(conn, patients, doctors, bus, doctor):
    from app.appointments import AppointmentService
    svc = AppointmentService(conn, patients, doctors, bus,
                             clock=lambda: datetime(2026, 12, 2, 12, 30))
    slots = svc.free_slots(doctor.id, date(2026, 12, 2))
    assert [s.hour for s in slots] == [13, 14, 15, 16]


def test_list_filters_by_doctor_and_day(appointments, patient, doctor, doctors):
    other = doctors.add("Other", "Skin", 300)
    appointments.book(patient.id, doctor.id, TOMORROW_10)
    appointments.book(patient.id, other.id, datetime(2026, 12, 3, 11, 0))
    assert len(appointments.list()) == 2
    assert len(appointments.list(doctor_id=doctor.id)) == 1
    assert len(appointments.list(day=date(2026, 12, 3))) == 1


# ---- Observer pattern: events are published (mock isolates the listeners) ----
def test_booking_publishes_event(conn, patients, doctors, patient, doctor):
    from app.appointments import AppointmentService
    bus = Mock()
    svc = AppointmentService(conn, patients, doctors, bus, clock=lambda: NOW)
    a = svc.book(patient.id, doctor.id, TOMORROW_10)
    bus.publish.assert_called_once_with("appointment_booked", a)


def test_cancel_publishes_event(conn, patients, doctors, patient, doctor):
    from app.appointments import AppointmentService
    bus = Mock()
    svc = AppointmentService(conn, patients, doctors, bus, clock=lambda: NOW)
    a = svc.book(patient.id, doctor.id, TOMORROW_10)
    bus.reset_mock()
    svc.cancel(a.id)
    assert bus.publish.call_args[0][0] == "appointment_cancelled"


def test_failed_booking_publishes_nothing(conn, patients, doctors, patient, doctor):
    from app.appointments import AppointmentService
    bus = Mock()
    svc = AppointmentService(conn, patients, doctors, bus, clock=lambda: NOW)
    with pytest.raises(ValidationError):
        svc.book(patient.id, doctor.id, datetime(2026, 12, 2, 3, 0))
    bus.publish.assert_not_called()
