"""Flask web layer: JSON API, a small booking page, and the OpenAPI docs."""
from datetime import date, datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from . import db
from .appointments import AppointmentService
from .billing import BillingService, SdkPaymentAdapter
from .clients import ConsoleEmailClient, ConsoleSmsClient, FakePaymentSDK
from .doctors import DoctorService
from .errors import ClinicError, ValidationError
from .events import EventBus
from .notifications import AppointmentNotificationObserver, NotifierFactory
from .patients import PatientService
from .reports import ReportService

SPEC_PATH = Path(__file__).resolve().parent.parent / "docs" / "openapi.yaml"


def _parse_dt(value):
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError("start must be an ISO datetime like 2026-12-10T10:00")


def _parse_day(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError("date must look like 2026-12-10")


def create_app(db_path=":memory:", clock=datetime.now, email_client=None,
               sms_client=None, payment_sdk=None, welcome_email=False):
    """Application factory. Every external dependency can be injected.

    welcome_email: when True, a newly registered patient gets a welcome message
    on their preferred channel. It is off by default so tests stay unchanged.
    """
    app = Flask(__name__)
    conn = db.connect(db_path)

    patients = PatientService(conn)
    doctors = DoctorService(conn)
    bus = EventBus()
    appointments = AppointmentService(conn, patients, doctors, bus, clock=clock)
    factory = NotifierFactory(email_client or ConsoleEmailClient(),
                              sms_client or ConsoleSmsClient())
    AppointmentNotificationObserver(factory, patients, doctors).attach(bus)
    billing = BillingService(conn, appointments, patients, doctors,
                             SdkPaymentAdapter(payment_sdk or FakePaymentSDK()))
    reports = ReportService(conn)

    @app.errorhandler(ClinicError)
    def handle_clinic_error(err):
        return jsonify(error=str(err)), err.status_code

    # ---- pages and docs ------------------------------------------------
    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/openapi.yaml")
    def openapi_spec():
        return send_file(SPEC_PATH, mimetype="application/yaml")

    @app.get("/docs")
    def swagger_ui():
        return render_template("swagger.html")

    # ---- patients ------------------------------------------------------
    @app.post("/api/patients")
    def add_patient():
        data = request.get_json(silent=True) or {}
        p = patients.add(data.get("name"), data.get("phone"), data.get("age"),
                         email=data.get("email"),
                         insured=data.get("insured", False),
                         preferred_channel=data.get("preferred_channel", "email"))
        if welcome_email:
            bus.publish("patient_registered", p)
        return jsonify(p.to_dict()), 201

    @app.get("/api/patients")
    def list_patients():
        return jsonify([p.to_dict() for p in patients.list()])

    @app.get("/api/patients/search")
    def search_patients():
        return jsonify([p.to_dict() for p in patients.search(request.args.get("name", ""))])

    @app.get("/api/patients/<int:patient_id>")
    def get_patient(patient_id):
        return jsonify(patients.get(patient_id).to_dict())

    # ---- doctors -------------------------------------------------------
    @app.post("/api/doctors")
    def add_doctor():
        data = request.get_json(silent=True) or {}
        d = doctors.add(data.get("name"), data.get("specialty"), data.get("fee"),
                        data.get("start_hour", 9), data.get("end_hour", 17))
        return jsonify(d.to_dict()), 201

    @app.get("/api/doctors")
    def list_doctors():
        return jsonify([d.to_dict() for d in doctors.list(request.args.get("specialty"))])

    @app.get("/api/doctors/<int:doctor_id>/slots")
    def doctor_slots(doctor_id):
        day = _parse_day(request.args.get("date"))
        slots = appointments.free_slots(doctor_id, day)
        return jsonify([s.isoformat(timespec="minutes") for s in slots])

    # ---- appointments --------------------------------------------------
    @app.post("/api/appointments")
    def book():
        data = request.get_json(silent=True) or {}
        appt = appointments.book(data.get("patient_id"), data.get("doctor_id"),
                                 _parse_dt(data.get("start")))
        return jsonify(appt.to_dict()), 201

    @app.get("/api/appointments")
    def list_appointments():
        day = request.args.get("date")
        doctor_id = request.args.get("doctor_id", type=int)
        found = appointments.list(doctor_id, _parse_day(day) if day else None)
        return jsonify([a.to_dict() for a in found])

    @app.post("/api/appointments/<int:appointment_id>/cancel")
    def cancel(appointment_id):
        return jsonify(appointments.cancel(appointment_id).to_dict())

    @app.post("/api/appointments/<int:appointment_id>/complete")
    def complete(appointment_id):
        return jsonify(appointments.complete(appointment_id).to_dict())

    # ---- billing -------------------------------------------------------
    @app.post("/api/appointments/<int:appointment_id>/invoice")
    def create_invoice(appointment_id):
        return jsonify(billing.create_invoice(appointment_id).to_dict()), 201

    @app.get("/api/invoices/<int:invoice_id>")
    def get_invoice(invoice_id):
        return jsonify(billing.get(invoice_id).to_dict())

    @app.post("/api/invoices/<int:invoice_id>/pay")
    def pay_invoice(invoice_id):
        return jsonify(billing.pay(invoice_id).to_dict())

    # ---- reports -------------------------------------------------------
    @app.get("/api/reports/daily")
    def daily_report():
        return jsonify(reports.daily_summary(_parse_day(request.args.get("date"))))

    return app
