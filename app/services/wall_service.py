import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.knight_repository import KnightRepository
from database.repositories.user_repository import UserRepository
from database.repositories.login_ip_repository import LoginIpRepository

logger = logging.getLogger(__name__)

def is_exiled(user_id):
    try:
        with Session() as session:
            user = UserRepository(session).get_by_id(int(user_id))
            return bool(user and user.is_exiled)
    except Exception:
        logger.exception("wall_service.is_exiled failed")
        return False


def exile_knight(session, knight, lord_id):
    KnightRepository(session).remove_from_house(knight)
    UserRepository(session).exile(knight.user_id, lord_id)


def return_from_wall(lord_id, knight_id):
    try:
        with Session.begin() as session:
            knight = KnightRepository(session).get_by_id(int(knight_id))
            user_repo = UserRepository(session)
            user = user_repo.get_by_id(int(knight.user_id)) if knight else None

            if not user or user.exiled_by != int(lord_id):
                return None, "Exiled knight not found."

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