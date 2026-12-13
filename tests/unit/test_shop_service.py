"""How shop items are shown to the knight."""
from app.services.shop_service import describe_item
from tests.builders import item


def test_item_is_described_with_a_short_stat_label():
    sword = item("strength", 2, item_id=3)

    assert describe_item(sword) == {
        "id": 3, "name": "Longsword", "slot": "weapon", "bonus": "+2 STR", "price": 40,
    }


def test_missing_item_is_none():
    assert describe_item(None) is None
