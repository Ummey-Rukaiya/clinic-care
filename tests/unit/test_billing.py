from unittest.mock import Mock

import pytest

from app.billing import (ChildDiscountFee, InsuranceFee, SdkPaymentAdapter,
                         SeniorDiscountFee, StandardFee, select_strategy)
from app.errors import ConflictError, NotFoundError, PaymentError
from tests.conftest import TOMORROW_10


# ---- Strategy pattern ----------------------------------------------------
def test_standard_fee():
    assert StandardFee().compute(1000) == 1000


def test_senior_gets_20_percent_off():
    assert SeniorDiscountFee().compute(1000) == 800


def test_insured_pays_30_percent_copay():
    assert InsuranceFee().compute(1000) == 300


def test_fee_is_rounded_to_two_decimals():
    assert SeniorDiscountFee().compute(333.333) == 266.67


def test_strategy_selection(patients):
    young = patients.add("Y", "01712345678", 30, preferred_channel="sms")
    old = patients.add("O", "01712345679", 60, preferred_channel="sms")
    insured_old = patients.add("I", "01712345670", 70, insured=True, preferred_channel="sms")
    assert isinstance(select_strategy(young), StandardFee)
    assert isinstance(select_strategy(old), SeniorDiscountFee)
    assert isinstance(select_strategy(insured_old), InsuranceFee)   # insurance wins


# ---- Adapter pattern (SDK is mocked) ---------------------------------------
def test_adapter_converts_taka_to_paisa_and_returns_receipt():
    sdk = Mock()
    sdk.make_payment.return_value = {"status": "OK", "txn": "T9"}
    assert SdkPaymentAdapter(sdk).pay(12.5, "INV-1") == "T9"
    sdk.make_payment.assert_called_once_with(1250, "INV-1")


def test_adapter_raises_when_declined():
    sdk = Mock()
    sdk.make_payment.return_value = {"status": "DECLINED"}
    with pytest.raises(PaymentError):
        SdkPaymentAdapter(sdk).pay(10, "INV-1")


def test_adapter_raises_when_provider_is_unreachable():
    sdk = Mock()
    sdk.make_payment.side_effect = TimeoutError("slow")
    with pytest.raises(PaymentError):
        SdkPaymentAdapter(sdk).pay(10, "INV-1")


# ---- BillingService ---------------------------------------------------------
def _completed(appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    return appointments.complete(a.id)


def test_invoice_uses_doctor_fee_and_strategy(billing, appointments, patient, doctor):
    a = _completed(appointments, patient, doctor)
    inv = billing.create_invoice(a.id)
    assert (inv.amount, inv.strategy, inv.status) == (1000.0, "standard", "unpaid")


def test_cannot_invoice_an_uncompleted_appointment(billing, appointments, patient, doctor):
    a = appointments.book(patient.id, doctor.id, TOMORROW_10)
    with pytest.raises(ConflictError):
        billing.create_invoice(a.id)


def test_only_one_invoice_per_appointment(billing, appointments, patient, doctor):
    a = _completed(appointments, patient, doctor)
    billing.create_invoice(a.id)
    with pytest.raises(ConflictError):
        billing.create_invoice(a.id)


def test_pay_marks_invoice_paid_and_stores_receipt(billing, appointments, patient, doctor, sdk):
    inv = billing.create_invoice(_completed(appointments, patient, doctor).id)
    paid = billing.pay(inv.id)
    assert (paid.status, paid.receipt) == ("paid", "TXN-1")
    sdk.make_payment.assert_called_once_with(100000, f"INV-{inv.id}")


def test_cannot_pay_twice(billing, appointments, patient, doctor, sdk):
    inv = billing.create_invoice(_completed(appointments, patient, doctor).id)
    billing.pay(inv.id)
    with pytest.raises(ConflictError):
        billing.pay(inv.id)
    assert sdk.make_payment.call_count == 1       # customer is not charged twice


def test_failed_payment_leaves_invoice_unpaid(billing, appointments, patient, doctor, sdk):
    inv = billing.create_invoice(_completed(appointments, patient, doctor).id)
    sdk.make_payment.return_value = {"status": "DECLINED"}
    with pytest.raises(PaymentError):
        billing.pay(inv.id)
    assert billing.get(inv.id).status == "unpaid"


def test_get_missing_invoice(billing):
    with pytest.raises(NotFoundError):
        billing.get(3)

def test_child_gets_10_percent_off(billing, appointments, patients, doctor):
    child = patients.add("Little Rahim", "01712345679", 10, preferred_channel="sms")
    a = appointments.book(child.id, doctor.id, TOMORROW_10)
    appointments.complete(a.id)
    assert billing.create_invoice(a.id).amount == 900.0

def test_child_discount_is_10_percent():
    assert ChildDiscountFee().compute(1000) == 900


def test_strategy_selection_picks_child_fee(patients):
    child = patients.add("C", "01712345671", 10, preferred_channel="sms")
    assert isinstance(select_strategy(child), ChildDiscountFee)