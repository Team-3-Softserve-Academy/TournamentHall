import logging
from app.services import GENERIC_ERROR
from app.services.shop_service import describe_item
from database.models import Session
from database.repositories.lord_repository import LordRepository
from database.repositories.tournament_repository import TournamentRepository
from database.repositories.user_repository import UserRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.house_repository import HouseRepository
from app.services.house_service import describe_unrecognized, RECOGNITION_APPROVALS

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
                data["house_status"] = "member" if profile.is_member else ("pending" if profile.is_pending else None)
                data["house_requested_at"] = (
                    profile.house_requested_at.strftime("%Y-%m-%d %H:%M UTC") if profile.house_requested_at else None
                )

            if user.role == "Lord":
                house = profile.house
                is_head = profile.is_member and house.head_id == profile.id
                active_head = is_head and profile.is_active
                data["is_active"] = profile.is_active
                data["is_head"] = is_head
                data["house_recognized"] = bool(house) and house.is_recognized
                data["approvals_needed"] = RECOGNITION_APPROVALS
                data["house_approvals"] = (
                    HouseRepository(session).count_approvals(house.id) if is_head and not house.is_recognized else None
                )
                data["houses_to_recognize"] = describe_unrecognized(session, profile.id) if active_head else []
                data["lord_requests"] = [
                    {
                        "lord_id": lord.id,
                        "full_name": lord.full_name,
                        "requested_at": lord.house_requested_at.strftime("%Y-%m-%d %H:%M UTC"),
                    }
                    for lord in LordRepository(session).get_pending_by_house(house.id)
                ] if active_head else []
                data["join_requests"] = [
                    {
                        "knight_id": knight.id,
                        "full_name": knight.full_name,
                        "requested_at": knight.house_requested_at.strftime("%Y-%m-%d %H:%M UTC"),
                    }
                    for knight in KnightRepository(session).get_pending_by_house(profile.house_id)
                ] if profile.is_active else []
                data["exiled"] = [
                    {"knight_id": knight.id, "full_name": knight.full_name}
                    for knight in KnightRepository(session).get_exiled_by(profile.id)
                ]

            if user.role == "Knight":
                data["strength"] = profile.strength
                data["dexterity"] = profile.dexterity
                data["protection"] = profile.protection
                data["is_white_knight"] = bool(profile.is_white_knight)
                data["tournaments"] = [
                    {
                        "tournament_id": e.tournament_discipline.tournament.id,
                        "tournament": e.tournament_discipline.tournament.name,
                        "held_on": e.tournament_discipline.tournament.held_on.strftime("%d %b %Y"),
                        "discipline": e.tournament_discipline.discipline,
                        "held": e.tournament_discipline.held_at is not None,
                        "score": e.score,
                        "is_winner": e.is_winner,
                    }
                    for e in TournamentRepository(session).get_entries_by_knight(profile.id)
                ]
                data["wins"] = sum(1 for t in data["tournaments"] if t["is_winner"])
                data["gold"] = profile.gold
                data["weapon"] = describe_item(profile.weapon)
                data["armor"] = describe_item(profile.armor)

            return data, None

    except Exception:
        logger.exception("cabinet_service.get_cabinet failed")
        return None, GENERIC_ERROR