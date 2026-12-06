import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.lord_repository import LordRepository

logger = logging.getLogger(__name__)

DECISIONS = ("approve", "decline")


def decide_lord_request(head_id, lord_id, decision):
    if decision not in DECISIONS:
        return None, "Unknown decision."

    try:
        with Session.begin() as session:
            repo = LordRepository(session)
            head = repo.get_by_id(int(head_id))
            lord = repo.get_by_id(int(lord_id))

            if not head or not head.is_active or head.house.head_id != head.id:
                return None, "Only the head of the house can decide lord requests."
            if not lord or not lord.is_pending or lord.house_id != head.house_id:
                return None, "Join request not found."

            name = lord.full_name
            if decision == "approve":
                repo.approve_request(lord)
                return f"{name} is now a lord of your house.", None

            repo.remove_from_house(lord)
            return f"{name}'s request was declined.", None

    except Exception:
        logger.exception("lord_membership_service.decide_lord_request failed")
        return None, GENERIC_ERROR