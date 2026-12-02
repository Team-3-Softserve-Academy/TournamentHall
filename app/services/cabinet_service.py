import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.user_repository import UserRepository
from database.repositories.knight_repository import KnightRepository

logger = logging.getLogger(__name__)

def get_cabinet(user_id):
    try:
        with Session() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_id(int(user_id))

            if not user:
                return None, "User not found."

            if user.role == "Admin":
                return {"login": user.login, "role": user.role}, None

            profile = user_repo.get_profile(user)
            if not profile:
                logger.error("User %s has no %s profile", user.id, user.role)
                return None, GENERIC_ERROR

            data = {
                "login": user.login,
                "role": user.role,
                "full_name": profile.full_name,
                "photo_url": getattr(profile, "photo_url", None),
            }

            if user.role in ("Lord", "Knight"):
                data["house_id"] = profile.house_id
                data["house"] = profile.house.name if profile.house else None
                data["house_motto"] = profile.house.motto if profile.house else None

            if user.role == "Lord":
                data["join_requests"] = [
                    {
                        "knight_id": knight.id,
                        "full_name": knight.full_name,
                        "requested_at": knight.house_requested_at.strftime("%Y-%m-%d %H:%M UTC"),
                    }
                    for knight in KnightRepository(session).get_pending_by_house(profile.house_id)
                ]
                data["exiled"] = [
                    {"knight_id": knight.id, "full_name": knight.full_name}
                    for knight in KnightRepository(session).get_exiled_by(profile.id)
                ]

            if user.role == "Knight":
                data["strength"] = profile.strength
                data["dexterity"] = profile.dexterity
                data["protection"] = profile.protection
                data["is_white_knight"] = bool(profile.is_white_knight)
                data["house_status"] = "member" if profile.is_member else (
                    "pending" if profile.is_pending else None
                )
                data["house_requested_at"] = (
                    profile.house_requested_at.strftime("%Y-%m-%d %H:%M UTC") if profile.house_requested_at else None
                )

            return data, None

    except Exception:
        logger.exception("cabinet_service.get_cabinet failed")
        return None, GENERIC_ERROR