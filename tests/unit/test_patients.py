import pytest

from app.errors import NotFoundError, ValidationError


def test_add_patient_persists_and_returns_it(patients):
    p = patients.add("Rahim", "01712345678", 30, email="r@example.com")
    assert p.id == 1
    assert patients.get(1).name == "Rahim"


def test_add_patient_requires_name(patients):
    with pytest.raises(ValidationError):
        patients.add("  ", "01712345678", 30, email="r@example.com")


@pytest.mark.parametrize("phone", ["", "abc", "123", "1" * 16])
def test_add_patient_rejects_bad_phone(patients, phone):
    with pytest.raises(ValidationError):
        patients.add("Rahim", phone, 30, email="r@example.com")


@pytest.mark.parametrize("age", [-1, 121, "30", True])
def test_add_patient_rejects_bad_age(patients, age):
    with pytest.raises(ValidationError):
        patients.add("Rahim", "01712345678", age, email="r@example.com")


def test_email_channel_needs_an_email(patients):
    with pytest.raises(ValidationError):
        patients.add("Rahim", "01712345678", 30, preferred_channel="email")


def test_sms_channel_does_not_need_email(patients):
    p = patients.add("Rahim", "01712345678", 30, preferred_channel="sms")
    assert p.email is None


def test_unknown_channel_is_rejected(patients):
    with pytest.raises(ValidationError):
        patients.add("Rahim", "01712345678", 30, email="r@e.com", preferred_channel="pigeon")


def test_get_missing_patient(patients):
    with pytest.raises(NotFoundError):
        patients.get(99)


def test_list_patients_in_id_order(patients):
    patients.add("A", "01712345678", 20, preferred_channel="sms")
    patients.add("B", "01712345679", 21, preferred_channel="sms")
    assert [p.name for p in patients.list()] == ["A", "B"]

def test_search_finds_partial_name_ignoring_case(patients):
    patients.add("Rahim Uddin", "01712345678", 30, preferred_channel="sms")
    patients.add("Karim Ali", "01812345678", 40, preferred_channel="sms")
    assert [p.name for p in patients.search("rah")] == ["Rahim Uddin"]


def test_search_with_no_match_returns_empty_list(patients):
    assert patients.search("zzz") == []