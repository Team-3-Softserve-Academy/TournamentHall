import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.house_repository import HouseRepository
from database.repositories.lord_repository import LordRepository

logger = logging.getLogger(__name__)

RECOGNITION_APPROVALS = 3

def get_all_houses():
    try:
        with Session() as session:
            return [
                {"id": house.id, "name": house.name}
                for house in HouseRepository(session).get_recognized()
            ], None
    except Exception:
        logger.exception("house_service.get_all_houses failed")
        return None, GENERIC_ERROR


def describe_unrecognized(session, lord_id=None):
    repo = HouseRepository(session)
    counts = repo.approval_counts()
    approved = repo.get_approved_house_ids(lord_id) if lord_id else set()
    return [
        {
            "id": house.id,
            "name": house.name,
            "motto": house.motto,
            "head": house.head.full_name if house.head else None,
            "approvals": counts.get(house.id, 0),
            "approved_by_me": house.id in approved,
        }
        for house in repo.get_unrecognized()
    ]


def get_admin_overview():
    try:
        with Session() as session:
            return {
                "houses": describe_unrecognized(session),
                "can_recognize": HouseRepository(session).count_recognized() < RECOGNITION_APPROVALS,
                "approvals_needed": RECOGNITION_APPROVALS,
            }, None
    except Exception:
        logger.exception("house_service.get_admin_overview failed")
        return None, GENERIC_ERROR


def approve_house(lord_profile_id, house_id):
    try:
        with Session.begin() as session:
            repo = HouseRepository(session)
            lord = LordRepository(session).get_by_id(int(lord_profile_id))
            house = repo.get_by_id(int(house_id))

            if not house or house.is_recognized:
                return None, "This house is not waiting for recognition."
            if not lord or lord.house.head_id != lord.id or not lord.house.is_recognized:
                return None, "Only heads of recognized houses can approve new houses."
            if house.id in repo.get_approved_house_ids(lord.id):
                return None, f"You have already approved {house.name}."

            repo.add_approval(house.id, lord.id)
            if repo.count_approvals(house.id) >= RECOGNITION_APPROVALS:
                repo.recognize(house)
                return f"{house.name} is now recognized.", None
            return f"You approved {house.name}.", None
    except Exception:
        logger.exception("house_service.approve_house failed")
        return None, GENERIC_ERROR


def admin_recognize_house(house_id):
    try:
        with Session.begin() as session:
            repo = HouseRepository(session)
            house = repo.get_by_id(int(house_id))
            if not house or house.is_recognized:
                return None, "This house is not waiting for recognition."
            if repo.count_recognized() >= RECOGNITION_APPROVALS:
                return None, "There are enough recognized houses: new houses are approved by heads of houses."
            repo.recognize(house)
            return f"{house.name} is now recognized.", None
    except Exception:
        logger.exception("house_service.admin_recognize_house failed")
        return None, GENERIC_ERROR