from unittest.mock import Mock

import pytest

from app.errors import ValidationError
from app.notifications import (AppointmentNotificationObserver, EmailNotifier,
                               NotifierFactory, SmsNotifier)
from tests.conftest import TOMORROW_10


def test_factory_builds_the_right_notifier():
    f = NotifierFactory(Mock(), Mock())
    assert isinstance(f.create("email"), EmailNotifier)
    assert isinstance(f.create("sms"), SmsNotifier)


def test_factory_rejects_unknown_channel():
    with pytest.raises(ValidationError):
        NotifierFactory(Mock(), Mock()).create("fax")


def test_email_notifier_uses_the_email_client(patient):
    client = Mock()
    EmailNotifier(client).send(patient, "hi")
    client.send_message.assert_called_once_with(
        "rahim@example.com", "Clinic appointment update", "hi")


def test_sms_notifier_uses_the_sms_client(patients):
    p = patients.add("Karim", "01812345678", 40, preferred_channel="sms")
    client = Mock()
    SmsNotifier(client).send(p, "hi")
    client.send_sms.assert_called_once_with("01812345678", "hi")


def test_observer_emails_patient_when_booked(appointments, bus, patients, doctors,
                                             patient, doctor):
    email, sms = Mock(), Mock()
    AppointmentNotificationObserver(NotifierFactory(email, sms), patients, doctors).attach(bus)
    appointments.book(patient.id, doctor.id, TOMORROW_10)
    email.send_message.assert_called_once()
    body = email.send_message.call_args[0][2]
    assert "Rahim Uddin" in body and "Farhana Islam" in body and "booked" in body
    sms.send_sms.assert_not_called()


def test_observer_uses_sms_when_patient_prefers_it(appointments, bus, patients, doctors,
                                                   doctor):
    p = patients.add("Karim", "01812345678", 40, preferred_channel="sms")
    email, sms = Mock(), Mock()
    AppointmentNotificationObserver(NotifierFactory(email, sms), patients, doctors).attach(bus)
    a = appointments.book(p.id, doctor.id, TOMORROW_10)
    appointments.cancel(a.id)
    assert sms.send_sms.call_count == 2
    assert "cancelled" in sms.send_sms.call_args[0][1]
    email.send_message.assert_not_called()


def test_booking_still_succeeds_if_email_server_is_down(appointments, bus, patients,
                                                        doctors, patient, doctor):
    email = Mock()
    email.send_message.side_effect = ConnectionError("smtp down")
    AppointmentNotificationObserver(NotifierFactory(email, Mock()), patients, doctors).attach(bus)
    assert appointments.book(patient.id, doctor.id, TOMORROW_10).status == "booked"
