# Clinic Care

A small clinic appointment and billing system for **CSE 3206 – Software Engineering Sessional** (RUET, 22 Series).

![CI](https://github.com/<your-username>/clinic-care/actions/workflows/ci.yml/badge.svg)

## What it does

| # | Module | File | Purpose |
|---|--------|------|---------|
| 1 | Patients | `app/patients.py` | Register patients, validate data |
| 2 | Doctors | `app/doctors.py` | Doctors, fees, working hours |
| 3 | Appointments | `app/appointments.py` | Book, cancel, complete; no double booking; free slots |
| 4 | Notifications | `app/notifications.py` | Email or SMS when a booking changes |
| 5 | Billing | `app/billing.py` | Invoices, discounts, payment |
| 6 | Reports | `app/reports.py` | Daily counts and revenue |

Data is stored persistently in SQLite (`clinic.db`).

## Design patterns

| Pattern | Category | Where |
|---------|----------|-------|
| Factory Method | Creational | `NotifierFactory` in `notifications.py` |
| Observer | Behavioral | `EventBus` in `events.py` + `AppointmentNotificationObserver` |
| Strategy | Behavioral | `FeeStrategy` subclasses in `billing.py` |
| Adapter | Structural | `SdkPaymentAdapter` in `billing.py` |

```mermaid
classDiagram
    class EventBus { +subscribe(event, handler) +publish(event, payload) }
    class AppointmentService { +book() +cancel() +complete() +free_slots() }
    class AppointmentNotificationObserver { +on_booked() +on_cancelled() }
    class NotifierFactory { +create(channel) Notifier }
    class Notifier { <<abstract>> +send(patient, message) }
    class EmailNotifier
    class SmsNotifier
    class FeeStrategy { <<abstract>> +compute(base_fee) }
    class StandardFee
    class SeniorDiscountFee
    class InsuranceFee
    class BillingService { +create_invoice() +pay() }
    class PaymentGateway { <<abstract>> +pay(amount, ref) }
    class SdkPaymentAdapter
    class PaymentSDK { +make_payment(paisa, ref) }
    AppointmentService --> EventBus : publishes
    AppointmentNotificationObserver ..> EventBus : subscribes
    AppointmentNotificationObserver --> NotifierFactory
    NotifierFactory ..> Notifier
    Notifier <|-- EmailNotifier
    Notifier <|-- SmsNotifier
    BillingService --> FeeStrategy
    FeeStrategy <|-- StandardFee
    FeeStrategy <|-- SeniorDiscountFee
    FeeStrategy <|-- InsuranceFee
    BillingService --> PaymentGateway
    PaymentGateway <|-- SdkPaymentAdapter
    SdkPaymentAdapter --> PaymentSDK : wraps
```

## Run it

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                                          # http://127.0.0.1:5000
```

* Booking page: `http://127.0.0.1:5000/`
* API docs (Swagger UI): `http://127.0.0.1:5000/docs`
* Raw OpenAPI spec: `docs/openapi.yaml`

## Test it

```bash
pytest --cov=app --cov-report=term-missing
```

* Unit tests use **mocks** for the email client, SMS client, payment SDK and the event bus.
* Time is injected (`clock=`) so tests never depend on the real date.
* `tests/unit/test_openapi_contract.py` fails if the API and `docs/openapi.yaml` drift apart.
* `tests/e2e/` holds the Selenium test (needs Chrome; skipped if unavailable).

## Extending

* New fee rule: add a `FeeStrategy` subclass and one line in `select_strategy`.
* New notification channel: add a `Notifier` subclass and one branch in `NotifierFactory.create`.
* New payment provider: write another `PaymentGateway` adapter; `BillingService` does not change.
* New reaction to bookings: `bus.subscribe("appointment_booked", handler)`.

## Branch and commit conventions

* Branches: `feature/<short-name>`, `fix/<short-name>`, `docs/<short-name>`
* Commits: `feat: ...`, `test: ...`, `fix: ...`, `docs: ...`, `refactor: ...`, `ci: ...`
* Every change goes through a pull request into `main`; CI must pass.

## AI assistance statement

Parts of the initial code, tests and documentation were drafted with an AI assistant (Claude). The author reviewed, ran and can explain all of it, and made the later changes herself (see Git history).
