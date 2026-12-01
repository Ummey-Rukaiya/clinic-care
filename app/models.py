"""Plain data objects shared by all modules."""
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class Patient:
    id: int
    name: str
    phone: str
    email: str | None
    age: int
    insured: bool
    preferred_channel: str

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["name"], row["phone"], row["email"],
                   row["age"], bool(row["insured"]), row["preferred_channel"])

    def to_dict(self):
        return asdict(self)


@dataclass
class Doctor:
    id: int
    name: str
    specialty: str
    fee: float
    start_hour: int
    end_hour: int

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["name"], row["specialty"], row["fee"],
                   row["start_hour"], row["end_hour"])

    def to_dict(self):
        return asdict(self)


@dataclass
class Appointment:
    id: int
    patient_id: int
    doctor_id: int
    start: datetime
    status: str

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["patient_id"], row["doctor_id"],
                   datetime.fromisoformat(row["start"]), row["status"])

    def to_dict(self):
        d = asdict(self)
        d["start"] = self.start.isoformat(timespec="minutes")
        return d


@dataclass
class Invoice:
    id: int
    appointment_id: int
    amount: float
    strategy: str
    status: str
    receipt: str | None

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["appointment_id"], row["amount"],
                   row["strategy"], row["status"], row["receipt"])

    def to_dict(self):
        return asdict(self)
