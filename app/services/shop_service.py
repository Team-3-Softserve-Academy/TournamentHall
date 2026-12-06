import logging
from app.services import GENERIC_ERROR
from database.models import Session, ITEM_SLOTS
from database.repositories.item_repository import ItemRepository
from database.repositories.knight_repository import KnightRepository

logger = logging.getLogger(__name__)

STAT_LABELS = {"strength": "STR", "dexterity": "DEX", "protection": "PRO"}


def describe_item(item):
    if not item:
        return None
    return {"id": item.id, "name": item.name, "slot": item.slot,
            "bonus": f"+{item.bonus} {STAT_LABELS[item.stat]}", "price": item.price}


def get_shop(knight_profile_id):
    try:
        with Session() as session:
            knight = KnightRepository(session).get_by_id(int(knight_profile_id))
            if not knight:
                return None, "Only knights can use the shop."
            equipped = {knight.weapon_item_id, knight.armor_item_id}
            items = []
            for item in ItemRepository(session).get_all():
                data = describe_item(item)
                data["equipped"] = item.id in equipped
                data["affordable"] = item.price <= knight.gold
                items.append(data)
            return {
                "gold": knight.gold,
                "weapon": describe_item(knight.weapon),
                "armor": describe_item(knight.armor),
                "catalog": items,
            }, None
    except Exception:
        logger.exception("shop_service.get_shop failed")
        return None, GENERIC_ERROR


def buy_item(knight_profile_id, item_id):
    try:
        with Session.begin() as session:
            knight = KnightRepository(session).get_for_update(int(knight_profile_id))
            item = ItemRepository(session).get_by_id(int(item_id))
            if not knight:
                return None, "Only knights can use the shop."
            if not item or item.slot not in ITEM_SLOTS:
                return None, "Item not found."

            slot_attr = f"{item.slot}_item_id"
            if getattr(knight, slot_attr) == item.id:
                return None, f"You already have {item.name}."
            if knight.gold < item.price:
                return None, f"Not enough gold: {item.name} costs {item.price}, you have {knight.gold}."

            knight.gold -= item.price
            setattr(knight, slot_attr, item.id)
            return f"You bought {item.name} for {item.price} gold.", None
    except Exception:
        logger.exception("shop_service.buy_item failed")
        return None, GENERIC_ERROR