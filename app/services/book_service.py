import logging
from app.services import GENERIC_ERROR
from app.services.shop_service import describe_item
from database.models import Session
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository

logger = logging.getLogger(__name__)

def get_all_lords():
    try:
        with Session() as session:
            lords = LordRepository(session).get_all()
            return [
                {
                    "id": lord.id,
                    "role": "Lord",
                    "full_name": lord.full_name,
                    "house": lord.house.name if lord.is_member else None,
                    "house_motto": lord.house.motto if lord.is_member else None,
                    "photo_url": lord.photo_url,
                    "is_head": lord.is_member and lord.house.head_id == lord.id,
                    "house_unrecognized": lord.is_member and not lord.house.is_recognized,
                }
                for lord in lords
            ], None

    except Exception:
        logger.exception("book_service.get_all_lords failed")
        return None, GENERIC_ERROR


def _get_viewer_house_id(session, role, profile_id):
    if profile_id is None:
        return None

    if role == "Knight":
        viewer = KnightRepository(session).get_by_id(int(profile_id))
        return viewer.house_id if (viewer and viewer.is_member) else None

    if role == "Lord":
        viewer = LordRepository(session).get_by_id(int(profile_id))
        return viewer.house_id if (viewer and viewer.is_active) else None

    return None

def get_all_knights(current_role, current_profile_id, unlocked_id=None):
    try:
        with Session() as session:
            viewer_house_id = _get_viewer_house_id(session, current_role, current_profile_id)
            knights = KnightRepository(session).get_all()

            result = []
            for knight in knights:
                is_owner = (
                    current_role == "Knight"
                    and current_profile_id is not None
                    and knight.id == int(current_profile_id)
                )
                is_same_house = (
                    viewer_house_id is not None
                    and knight.is_member
                    and knight.house_id == viewer_house_id
                )
                can_view_stats = (
                        is_owner
                        or is_same_house
                        or bool(knight.is_white_knight)
                        or knight.id == unlocked_id
                )

                result.append({
                    "id": knight.id,
                    "role": "Knight",
                    "full_name": knight.full_name,
                    "house": knight.house.name if knight.is_member else None,
                    "house_motto": knight.house.motto if knight.is_member else None,
                    "photo_url": knight.photo_url,
                    "is_white_knight": bool(knight.is_white_knight),
                    "can_view_stats": can_view_stats,
                    "strength": knight.strength if can_view_stats else None,
                    "dexterity": knight.dexterity if can_view_stats else None,
                    "protection": knight.protection if can_view_stats else None,
                    "gold": knight.gold if can_view_stats else None,
                    "weapon": describe_item(knight.weapon) if can_view_stats else None,
                    "armor": describe_item(knight.armor) if can_view_stats else None,
                })

            return result, None

    except Exception:
        logger.exception("book_service.get_all_knights failed")
        return None, GENERIC_ERROR