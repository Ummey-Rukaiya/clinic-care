"""Module 3: booking, cancelling and completing appointments."""
from datetime import datetime, timedelta

from .errors import ConflictError, NotFoundError, ValidationError
from .models import Appointment

ACTIVE = ("booked", "completed")


class AppointmentService:
    def __init__(self, conn, patients, doctors, events, clock=datetime.now):
        self.conn = conn
        self.patients = patients
        self.doctors = doctors
        self.events = events
        self.clock = clock  # injected so tests control "now"

    def book(self, patient_id, doctor_id, start):
        self.patients.get(patient_id)          # raises NotFoundError
        doctor = self.doctors.get(doctor_id)
        if start.minute or start.second or start.microsecond:
            raise ValidationError("appointments start on the hour")
        if start <= self.clock():
            raise ValidationError("appointment must be in the future")
        if not doctor.start_hour <= start.hour < doctor.end_hour:
            raise ValidationError("outside the doctor's working hours")
        if self._is_taken(doctor_id, start):
            raise ConflictError("that slot is already booked")
        cur = self.conn.execute(
            "INSERT INTO appointments (patient_id, doctor_id, start, status)"
            " VALUES (?, ?, ?, 'booked')",
            (patient_id, doctor_id, start.isoformat(timespec="minutes")))
        self.conn.commit()
        appt = self.get(cur.lastrowid)
        self.events.publish("appointment_booked", appt)
        return appt

    def cancel(self, appointment_id):
        appt = self._change_status(appointment_id, "cancelled")
        self.events.publish("appointment_cancelled", appt)
        return appt

    def cancel_all(self):
        """Cancel every booked appointment and return how many were cancelled."""
        rows = self.conn.execute(
            "SELECT id FROM appointments WHERE status = 'booked'").fetchall()
        for row in rows:
            self.cancel(row[0])
        return len(rows)

    def complete(self, appointment_id):
        return self._change_status(appointment_id, "completed")

    def get(self, appointment_id):
        row = self.conn.execute(
            "SELECT * FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
        if row is None:
            raise NotFoundError(f"appointment {appointment_id} not found")
        return Appointment.from_row(row)

    def list(self, doctor_id=None, day=None):
        sql, args = "SELECT * FROM appointments WHERE 1=1", []
        if doctor_id is not None:
            sql += " AND doctor_id = ?"
            args.append(doctor_id)
        if day is not None:
            sql += " AND substr(start, 1, 10) = ?"
            args.append(day.isoformat())
        rows = self.conn.execute(sql + " ORDER BY start", args).fetchall()
        return [Appointment.from_row(r) for r in rows]

    def free_slots(self, doctor_id, day):
        doctor = self.doctors.get(doctor_id)
        now = self.clock()
        slots = []
        for hour in range(doctor.start_hour, doctor.end_hour):
            slot = datetime(day.year, day.month, day.day) + timedelta(hours=hour)
            if slot > now and not self._is_taken(doctor_id, slot):
                slots.append(slot)
        return slots

    # -- helpers ---------------------------------------------------------
    def _is_taken(self, doctor_id, start):
        row = self.conn.execute(
            "SELECT 1 FROM appointments WHERE doctor_id = ? AND start = ?"
            " AND status IN ('booked', 'completed')",
            (doctor_id, start.isoformat(timespec="minutes"))).fetchone()
        return row is not None

    def _change_status(self, appointment_id, new_status):
        appt = self.get(appointment_id)
        if appt.status != "booked":
            raise ConflictError(f"appointment is already {appt.status}")
        self.conn.execute("UPDATE appointments SET status = ? WHERE id = ?",
                          (new_status, appointment_id))
        self.conn.commit()
        return self.get(appointment_id)
