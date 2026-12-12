from datetime import date, timedelta

import pytest

from app.services.tournament_service import create_tournament

FUTURE = (date.today() + timedelta(days=30)).isoformat()
PAST = (date.today() - timedelta(days=2)).isoformat()
VALID = {"name": "Harvest Cup", "disciplines": ["joust"], "description": "Autumn tourney", "held_on": FUTURE}


@pytest.mark.parametrize("change, error", [
    ({"name": ""}, "Name is required"),
    ({"name": "x" * 101}, "Name is required"),
    ({"disciplines": []}, "Choose at least one discipline."),
    ({"disciplines": ["chess"]}, "Choose at least one discipline."),
    ({"description": ""}, "Description is required"),
    ({"held_on": "not-a-date"}, "Choose a valid date."),
    ({"held_on": PAST}, "The date can't be in the past."),
])
def test_invalid_tournament_is_rejected(change, error):
    result, err = create_tournament(1, {**VALID, **change})

    assert result is None
    assert err.startswith(error)