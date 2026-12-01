"""Module 5: invoices and payment.

Patterns here:
  * Strategy (behavioral): FeeStrategy subclasses calculate the amount due.
  * Adapter (structural): SdkPaymentAdapter hides the payment SDK's API.
"""
from abc import ABC, abstractmethod

from .errors import ConflictError, NotFoundError, PaymentError
from .models import Invoice


class FeeStrategy(ABC):
    name = ""

    @abstractmethod
    def compute(self, base_fee):
        ...


class StandardFee(FeeStrategy):
    name = "standard"

    def compute(self, base_fee):
        return round(base_fee, 2)


class SeniorDiscountFee(FeeStrategy):
    name = "senior"

    def compute(self, base_fee):
        return round(base_fee * 0.80, 2)      # 20% off


class InsuranceFee(FeeStrategy):
    name = "insurance"

    def compute(self, base_fee):
        return round(base_fee * 0.30, 2)      # patient pays a 30% co-pay

class ChildDiscountFee(FeeStrategy):
    name = "child"

    def compute(self, base_fee):
        return round(base_fee * 0.90, 2)      # 10% off

def select_strategy(patient):
    # staff rule goes here
    # vip rule goes here
    if patient.insured:
        return InsuranceFee()
    if patient.age >= 60:
        return SeniorDiscountFee()
    if patient.age < 18:
        return ChildDiscountFee()
    return StandardFee()


class PaymentGateway(ABC):
    """The interface our app wants."""

    @abstractmethod
    def pay(self, amount, reference):
        """Return a receipt string or raise PaymentError."""


class SdkPaymentAdapter(PaymentGateway):
    """Adapts the third-party SDK (paisa, dict responses) to PaymentGateway."""

    def __init__(self, sdk):
        self.sdk = sdk

    def pay(self, amount, reference):
        try:
            resp = self.sdk.make_payment(round(amount * 100), reference)
        except Exception as exc:
            raise PaymentError(f"payment provider unreachable: {exc}") from exc
        if resp.get("status") != "OK":
            raise PaymentError("payment was declined")
        return resp["txn"]


class BillingService:
    def __init__(self, conn, appointments, patients, doctors, gateway):
        self.conn = conn
        self.appointments = appointments
        self.patients = patients
        self.doctors = doctors
        self.gateway = gateway

    def create_invoice(self, appointment_id):
        appt = self.appointments.get(appointment_id)
        if appt.status != "completed":
            raise ConflictError("only completed appointments can be invoiced")
        exists = self.conn.execute(
            "SELECT 1 FROM invoices WHERE appointment_id = ?",
            (appointment_id,)).fetchone()
        if exists:
            raise ConflictError("this appointment already has an invoice")
        patient = self.patients.get(appt.patient_id)
        doctor = self.doctors.get(appt.doctor_id)
        strategy = select_strategy(patient)
        cur = self.conn.execute(
            "INSERT INTO invoices (appointment_id, amount, strategy) VALUES (?, ?, ?)",
            (appointment_id, strategy.compute(doctor.fee), strategy.name))
        self.conn.commit()
        return self.get(cur.lastrowid)

    def pay(self, invoice_id):
        invoice = self.get(invoice_id)
        if invoice.status == "paid":
            raise ConflictError("invoice is already paid")
        receipt = self.gateway.pay(invoice.amount, f"INV-{invoice.id}")
        self.conn.execute(
            "UPDATE invoices SET status = 'paid', receipt = ? WHERE id = ?",
            (receipt, invoice_id))
        self.conn.commit()
        return self.get(invoice_id)

    def get(self, invoice_id):
        row = self.conn.execute(
            "SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"invoice {invoice_id} not found")
        return Invoice.from_row(row)
