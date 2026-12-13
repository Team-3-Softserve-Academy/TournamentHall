import pytest

from app.services import tournament_service as ts
from tests.builders import discipline, entry, item, knight


@pytest.fixture
def rolls(mocker):
    def _set(*values):
        mocker.patch.object(ts, "_d20", side_effect=list(values))
    return _set


@pytest.mark.parametrize("name, stat", [
    ("joust", "strength"),
    ("melee", "protection"),
    ("archery", "dexterity"),
])
def test_score_uses_the_discipline_stat(rolls, name, stat):
    strong, weak = entry(1, knight(**{stat: 15})), entry(2, knight())
    rolls(10, 10)

    winner = ts.run_contest(discipline(name, [strong, weak]))

    assert (strong.score, weak.score) == (25, 15)
    assert winner is strong


def test_score_adds_equipment_bonus_for_that_stat_only(rolls):
    armed = entry(1, knight(strength=10, weapon=item("strength", 3), armor=item("protection", 2)))
    rolls(7, 7)

    ts.run_contest(discipline("joust", [armed, entry(2, knight())]))

    assert armed.roll == 7
    assert armed.score == 7 + 10 + 3


def test_tie_is_rerolled_until_one_winner(rolls):
    a, b = entry(1, knight()), entry(2, knight())
    rolls(10, 10,   # main rolls: tie
          4, 4,     # first re-roll: tie again
          2, 6)     # second re-roll: b wins

    winner = ts.run_contest(discipline("melee", [a, b]))

    assert winner is b
    assert b.is_winner and not a.is_winner
    assert a.score == b.score == 15, "re-rolls must not change the score"


def test_winner_gets_100_gold_others_get_10(rolls):
    first, second, third = knight(gold=50), knight(gold=50), knight(gold=0)
    td = discipline("archery", [entry(1, first), entry(2, second), entry(3, third)])
    rolls(20, 1, 1)

    ts.run_contest(td)

    assert (first.gold, second.gold, third.gold) == (150, 60, 10)
    assert td.held_at is not None


def test_d20_gives_every_value_from_1_to_20():
    assert {ts._d20() for _ in range(2000)} == set(range(1, 21))


@pytest.mark.parametrize("weapon, armor, stat, expected", [
    (None, None, "strength", 0),
    (item("strength", 3), None, "strength", 3),
    (item("strength", 3), item("strength", 2), "strength", 5),
    (item("strength", 3), item("protection", 2), "protection", 2),
    (item("dexterity", 4), None, "strength", 0),
])
def test_equipment_bonus_counts_only_items_for_the_stat(weapon, armor, stat, expected):
    assert ts.equipment_bonus(knight(weapon=weapon, armor=armor), stat) == expected