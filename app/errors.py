"""Domain errors. The web layer maps each one to an HTTP status code."""


class ClinicError(Exception):
    status_code = 400


class ValidationError(ClinicError):
    status_code = 400


class NotFoundError(ClinicError):
    status_code = 404


class ConflictError(ClinicError):
    status_code = 409


class PaymentError(ClinicError):
    status_code = 502
