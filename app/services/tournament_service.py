import logging
from datetime import date, datetime, timezone
from app.services import GENERIC_ERROR
from database.models import Session, DISCIPLINES
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.tournament_repository import TournamentRepository

logger = logging.getLogger(__name__)

NAME_MAX = 100
DESCRIPTION_MAX = 1000


def today():
    return datetime.now(timezone.utc).date()


def _summary(t):
    return {
        "id": t.id,
        "name": t.name,
        "held_on": t.held_on.strftime("%d %b %Y"),
        "is_past": t.held_on < today(),
        "discipline": t.discipline,
        "description": t.description,
        "lord": t.lord.full_name,
        "house": t.lord.house.name if t.lord.is_member else None,
        "participants_count": len(t.entries),
    }


def get_all_tournaments():
    try:
        with Session() as session:
            return [_summary(t) for t in TournamentRepository(session).get_all()], None
    except Exception:
        logger.exception("tournament_service.get_all_tournaments failed")
        return None, GENERIC_ERROR


def get_tournament(tournament_id, current_knight_id=None):
    try:
        with Session() as session:
            t = TournamentRepository(session).get_with_participants(int(tournament_id))
            if not t:
                return None, None
            data = _summary(t)
            data["participants"] = [
                {
                    "full_name": e.knight.full_name,
                    "house": e.knight.house.name if e.knight.is_member else None,
                    "photo_url": e.knight.photo_url,
                }
                for e in t.entries
            ]
            data["is_enrolled"] = any(e.knight_id == current_knight_id for e in t.entries)
            return data, None
    except Exception:
        logger.exception("tournament_service.get_tournament failed")
        return None, GENERIC_ERROR


def create_tournament(lord_profile_id, data):
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    discipline = (data.get("discipline") or "").strip()
    held_on_raw = (data.get("held_on") or "").strip()

    if not name or len(name) > NAME_MAX:
        return None, f"Name is required (up to {NAME_MAX} characters)."
    if discipline not in DISCIPLINES:
        return None, "Choose a discipline."
    if not description or len(description) > DESCRIPTION_MAX:
        return None, f"Description is required (up to {DESCRIPTION_MAX} characters)."
    try:
        held_on = date.fromisoformat(held_on_raw)
    except ValueError:
        return None, "Choose a valid date."
    if held_on < today():
        return None, "The date can't be in the past."

    try:
        with Session.begin() as session:
            lord = LordRepository(session).get_by_id(int(lord_profile_id))
            if not lord or not lord.is_active:
                return None, "Only lords of recognized houses can proclaim tournaments."
            t = TournamentRepository(session).create(lord.id, name, held_on, discipline, description)
            return {"id": t.id, "message": f"Tournament \"{name}\" proclaimed."}, None
    except Exception:
        logger.exception("tournament_service.create_tournament failed")
        return None, GENERIC_ERROR


def enroll(knight_profile_id, tournament_id):
    try:
        with Session.begin() as session:
            repo = TournamentRepository(session)
            knight = KnightRepository(session).get_by_id(int(knight_profile_id))
            t = repo.get_by_id(int(tournament_id))
            if not knight or not t:
                return None, "Tournament not found."
            if t.held_on < today():
                return None, "This tournament is over."
            if repo.get_entry(t.id, knight.id):
                return None, "You are already enrolled."
            repo.add_entry(t.id, knight.id)
            return f"You are enrolled in \"{t.name}\".", None
    except Exception:
        logger.exception("tournament_service.enroll failed")
        return None, GENERIC_ERROR


def withdraw(knight_profile_id, tournament_id):
    try:
        with Session.begin() as session:
            repo = TournamentRepository(session)
            t = repo.get_by_id(int(tournament_id))
            entry = repo.get_entry(t.id, int(knight_profile_id)) if t else None
            if not entry:
                return None, "You are not enrolled in this tournament."
            if t.held_on < today():
                return None, "This tournament is over."
            repo.remove_entry(entry)
            return f"You withdrew from \"{t.name}\".", None
    except Exception:
        logger.exception("tournament_service.withdraw failed")
        return None, GENERIC_ERROR