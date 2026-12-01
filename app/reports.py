"""Module 6: daily summary report."""


class ReportService:
    def __init__(self, conn):
        self.conn = conn

    def daily_summary(self, day):
        iso = day.isoformat()
        counts = {"booked": 0, "completed": 0, "cancelled": 0}
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM appointments"
            " WHERE substr(start, 1, 10) = ? GROUP BY status", (iso,)).fetchall()
        for row in rows:
            counts[row["status"]] = row["n"]
        revenue = self.conn.execute(
            "SELECT COALESCE(SUM(i.amount), 0) AS total FROM invoices i"
            " JOIN appointments a ON a.id = i.appointment_id"
            " WHERE i.status = 'paid' AND substr(a.start, 1, 10) = ?",
            (iso,)).fetchone()["total"]
        return {"date": iso, "appointments": counts, "revenue": round(revenue, 2)}
