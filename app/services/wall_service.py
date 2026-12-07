import logging
from app.services import GENERIC_ERROR
from database.models import Session
from datetime import datetime, timedelta, timezone
from database.repositories.lord_repository import LordRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.user_repository import UserRepository
from database.repositories.login_ip_repository import LoginIpRepository

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = timedelta(hours=24)

def enforce_wall(user_id):
    try:
        with Session.begin() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_id(int(user_id))
            if not user:
                return False
            if user.is_exiled:
                return True
            if user.role != "Knight":
                return False

            knight = user_repo.get_profile(user)
            if not knight or not knight.is_pending:
                return False

            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if now - knight.house_requested_at < REQUEST_TIMEOUT:
                return False

            head = knight.house.head
            if not head:
                KnightRepository(session).remove_from_house(knight)
                return False

            exile_knight(session, knight, head.id)
            return True

    except Exception:
        logger.exception("wall_service.enforce_wall failed")
        return False


def exile_knight(session, knight, lord_id):
    KnightRepository(session).remove_from_house(knight)
    UserRepository(session).exile(knight.user_id, lord_id)


def return_from_wall(lord_id, knight_id):
    try:
        with Session.begin() as session:
            knight = KnightRepository(session).get_by_id(int(knight_id))
            lord = LordRepository(session).get_by_id(int(lord_id))
            user_repo = UserRepository(session)
            user = user_repo.get_by_id(int(knight.user_id)) if knight else None

            if not user or user.exiled_by != int(lord_id):
                return None, "Exiled knight not found."
            if not lord or not lord.is_active:
                return None, "Only lords of recognized houses can return knights from the Wall."

            user_repo.release(user)
            return f"{knight.full_name} has returned from the Wall.", None

    except Exception:
        logger.exception("wall_service.return_from_wall failed")
        return None, GENERIC_ERROR


def is_ip_banned(ip, exempt_ips):
    if not ip or ip in exempt_ips:
        return False
    try:
        with Session() as session:
            return LoginIpRepository(session).is_banned(ip)
    except Exception:
        logger.exception("wall_service.is_ip_banned failed")
        return False