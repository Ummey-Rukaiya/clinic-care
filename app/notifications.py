"""Module 4: notifications.

Patterns here:
  * Factory Method (creational): NotifierFactory builds the right Notifier.
  * Observer (behavioral): AppointmentNotificationObserver listens on the EventBus.
"""
from abc import ABC, abstractmethod

from .errors import ValidationError


class Notifier(ABC):
    @abstractmethod
    def send(self, patient, message):
        ...


class EmailNotifier(Notifier):
    def __init__(self, email_client):
        self.client = email_client

    def send(self, patient, message):
        self.client.send_message(patient.email, "Clinic appointment update", message)


class SmsNotifier(Notifier):
    def __init__(self, sms_client):
        self.client = sms_client

    def send(self, patient, message):
        self.client.send_sms(patient.phone, message)


class NotifierFactory:
    def __init__(self, email_client, sms_client):
        self._email = email_client
        self._sms = sms_client

    def create(self, channel):
        if channel == "email":
            return EmailNotifier(self._email)
        if channel == "sms":
            return SmsNotifier(self._sms)
        raise ValidationError(f"unknown channel: {channel}")


class AppointmentNotificationObserver:
    def __init__(self, factory, patients, doctors):
        self.factory = factory
        self.patients = patients
        self.doctors = doctors

    def on_booked(self, appt):
        self._notify(appt, "booked")

    def on_cancelled(self, appt):
        self._notify(appt, "cancelled")

    def on_registered(self, patient):
        text = (f"Hello {patient.name}, welcome to Clinic Care. "
                f"You are registered as patient number {patient.id}.")
        self.factory.create(patient.preferred_channel).send(patient, text)

    def attach(self, bus):
        bus.subscribe("appointment_booked", self.on_booked)
        bus.subscribe("appointment_cancelled", self.on_cancelled)
        bus.subscribe("patient_registered", self.on_registered)

    def _notify(self, appt, what):
        patient = self.patients.get(appt.patient_id)
        doctor = self.doctors.get(appt.doctor_id)
        text = (f"Hello {patient.name}, your appointment with Dr. {doctor.name} "
                f"on {appt.start:%d %b %Y at %H:%M} has been {what}.")
        self.factory.create(patient.preferred_channel).send(patient, text)
