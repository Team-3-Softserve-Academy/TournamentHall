import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository
from app.services.wall_service import exile_knight

logger = logging.getLogger(__name__)

DECISIONS = ("approve", "decline", "reject")

def decide_join_request(lord_id, knight_id, decision):
    if decision not in DECISIONS:
        return None, "Unknown decision."

    try:
        with Session.begin() as session:
            lord = LordRepository(session).get_by_id(int(lord_id))
            knight_repo = KnightRepository(session)
            knight = knight_repo.get_by_id(int(knight_id))

            if not lord or not lord.is_active or not knight or not knight.is_pending or knight.house_id != lord.house_id:
                return None, "Join request not found."

            name = knight.full_name

            if decision == "approve":
                knight_repo.approve_request(knight)
                return f"{name} is now a member of your house.", None

            knight_repo.remove_from_house(knight)
            if decision == "decline":
                return f"{name}'s request was declined.", None

            exile_knight(session, knight, lord.id)
            return f"{name} was rejected as an impostor and sent to the Wall.", None

    except Exception:
        logger.exception("knight_membership_verification_service.decide_join_request failed")
        return None, GENERIC_ERROR