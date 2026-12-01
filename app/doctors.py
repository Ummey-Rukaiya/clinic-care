"""Module 2: doctors and their working hours."""
from .errors import NotFoundError, ValidationError
from .models import Doctor


class DoctorService:
    def __init__(self, conn):
        self.conn = conn

    def add(self, name, specialty, fee, start_hour=9, end_hour=17):
        if not (name or "").strip():
            raise ValidationError("name is required")
        if not (specialty or "").strip():
            raise ValidationError("specialty is required")
        if not isinstance(fee, (int, float)) or isinstance(fee, bool) or fee <= 0:
            raise ValidationError("fee must be a positive number")
        if not (isinstance(start_hour, int) and isinstance(end_hour, int)
                and 0 <= start_hour < end_hour <= 24):
            raise ValidationError("working hours must satisfy 0 <= start < end <= 24")
        cur = self.conn.execute(
            "INSERT INTO doctors (name, specialty, fee, start_hour, end_hour)"
            " VALUES (?, ?, ?, ?, ?)",
            (name.strip(), specialty.strip(), float(fee), start_hour, end_hour))
        self.conn.commit()
        return self.get(cur.lastrowid)

    def get(self, doctor_id):
        row = self.conn.execute(
            "SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"doctor {doctor_id} not found")
        return Doctor.from_row(row)

    def list(self, specialty=None):
        if specialty:
            rows = self.conn.execute(
                "SELECT * FROM doctors WHERE lower(specialty) = lower(?) ORDER BY id",
                (specialty,)).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM doctors ORDER BY id").fetchall()
        return [Doctor.from_row(r) for r in rows]
