"""Input validators shared by registration and profile editing."""
import pytest

from app.utils.validators import has_forbidden_chars, parse_knight_stats, validate_password


@pytest.mark.parametrize("password, valid", [
    ("short1", False),
    ("longpassword", False),
    ("password1", True),
    ("12345678", True),
])
def test_password_needs_8_characters_and_a_digit(password, valid):
    assert (validate_password(password) is None) is valid


@pytest.mark.parametrize("text, forbidden", [
    ("ser_arthur", False),
    ("", False),
    ("robert'; drop", True),
    ("<script>", True),
])
def test_forbidden_characters_are_detected(text, forbidden):
    assert has_forbidden_chars(text) is forbidden


@pytest.mark.parametrize("raw, expected", [
    (("1", "20", "10"), (1, 20, 10)),
    (("0", "5", "5"), None),
    (("21", "5", "5"), None),
    (("a", "5", "5"), None),
    ((None, "5", "5"), None),
])
def test_knight_stats_are_integers_from_1_to_20(raw, expected):
    stats, err = parse_knight_stats(*raw)

    assert stats == expected
    assert (err is None) is (expected is not None)
