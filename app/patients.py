"""Module 1: patient registration."""
from .errors import NotFoundError, ValidationError
from .models import Patient

CHANNELS = ("email", "sms")


class PatientService:
    def __init__(self, conn):
        self.conn = conn

    def add(self, name, phone, age, email=None, insured=False,
            preferred_channel="email"):
        name = (name or "").strip()
        phone = (phone or "").strip()
        if not name:
            raise ValidationError("name is required")
        digits = phone.lstrip("+")
        if not digits.isdigit() or not 7 <= len(digits) <= 15:
            raise ValidationError("phone must be 7-15 digits")
        if not isinstance(age, int) or isinstance(age, bool) or not 0 <= age <= 120:
            raise ValidationError("age must be a whole number from 0 to 120")
        if preferred_channel not in CHANNELS:
            raise ValidationError("preferred_channel must be 'email' or 'sms'")
        if preferred_channel == "email" and (not email or "@" not in email):
            raise ValidationError("a valid email is required for email notifications")
        cur = self.conn.execute(
            "INSERT INTO patients (name, phone, email, age, insured, preferred_channel)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (name, phone, email, age, int(bool(insured)), preferred_channel))
        self.conn.commit()
        return self.get(cur.lastrowid)

    def get(self, patient_id):
        row = self.conn.execute(
            "SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"patient {patient_id} not found")
        return Patient.from_row(row)

    def list(self):
        rows = self.conn.execute("SELECT * FROM patients ORDER BY id").fetchall()
        return [Patient.from_row(r) for r in rows]

    def search(self, text):
        rows = self.conn.execute(
            "SELECT * FROM patients WHERE lower(name) LIKE ? ORDER BY id",
            (f"%{text.lower()}%",)).fetchall()
        return [Patient.from_row(r) for r in rows]
