import pytest

from app.errors import NotFoundError, ValidationError


def test_add_doctor_defaults_to_9_to_5(doctors):
    d = doctors.add("Farhana", "Cardiology", 1000)
    assert (d.start_hour, d.end_hour) == (9, 17)


@pytest.mark.parametrize("fee", [0, -5, "100", None])
def test_fee_must_be_positive_number(doctors, fee):
    with pytest.raises(ValidationError):
        doctors.add("Farhana", "Cardiology", fee)


@pytest.mark.parametrize("start,end", [(10, 10), (12, 9), (-1, 5), (9, 25)])
def test_working_hours_must_be_sensible(doctors, start, end):
    with pytest.raises(ValidationError):
        doctors.add("Farhana", "Cardiology", 500, start, end)


def test_name_and_specialty_required(doctors):
    with pytest.raises(ValidationError):
        doctors.add("", "Cardiology", 500)
    with pytest.raises(ValidationError):
        doctors.add("Farhana", " ", 500)


def test_filter_by_specialty_ignores_case(doctors):
    doctors.add("A", "Cardiology", 500)
    doctors.add("B", "Dermatology", 400)
    assert [d.name for d in doctors.list("cardiology")] == ["A"]
    assert len(doctors.list()) == 2


def test_get_missing_doctor(doctors):
    with pytest.raises(NotFoundError):
        doctors.get(7)
