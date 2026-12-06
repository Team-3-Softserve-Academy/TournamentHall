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
        "disciplines": [d.discipline for d in t.disciplines],
        "description": t.description,
        "lord": t.lord.full_name,
        "house": t.lord.house.name if t.lord.is_member else None,
        "participants_count": len({e.knight_id for d in t.disciplines for e in d.entries}),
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
            data["disciplines"] = [
                {
                    "discipline": d.discipline,
                    "held": d.held_at is not None,
                    "is_enrolled": any(e.knight_id == current_knight_id for e in d.entries),
                    "participants": [
                        {
                            "full_name": e.knight.full_name,
                            "house": e.knight.house.name if e.knight.is_member else None,
                            "photo_url": e.knight.photo_url,
                        }
                        for e in d.entries
                    ],
                }
                for d in t.disciplines
            ]
            return data, None
    except Exception:
        logger.exception("tournament_service.get_tournament failed")
        return None, GENERIC_ERROR


def create_tournament(lord_profile_id, data):
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    chosen = data.get("disciplines") or []
    disciplines = [d for d in DISCIPLINES if d in chosen]
    held_on_raw = (data.get("held_on") or "").strip()

    if not name or len(name) > NAME_MAX:
        return None, f"Name is required (up to {NAME_MAX} characters)."
    if not disciplines:
        return None, "Choose at least one discipline."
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
            t = TournamentRepository(session).create(lord.id, name, held_on, disciplines, description)
            return {"id": t.id, "message": f"Tournament \"{name}\" proclaimed."}, None
    except Exception:
        logger.exception("tournament_service.create_tournament failed")
        return None, GENERIC_ERROR


def _load(session, knight_profile_id, tournament_id, discipline):
    repo = TournamentRepository(session)
    knight = KnightRepository(session).get_by_id(int(knight_profile_id))
    t = repo.get_by_id(int(tournament_id))
    td = repo.get_discipline(t.id, discipline) if t else None
    return repo, knight, t, td


def _is_closed(t, td):
    return t.held_on < today() or td.held_at is not None


def enroll(knight_profile_id, tournament_id, discipline):
    try:
        with Session.begin() as session:
            repo, knight, t, td = _load(session, knight_profile_id, tournament_id, discipline)
            if not knight or not td:
                return None, "Tournament or discipline not found."
            if _is_closed(t, td):
                return None, "This discipline is over."
            if repo.get_entry(td.id, knight.id):
                return None, f"You are already enrolled in {discipline}."
            repo.add_entry(td.id, knight.id)
            return f"You are enrolled in {discipline} at \"{t.name}\".", None
    except Exception:
        logger.exception("tournament_service.enroll failed")
        return None, GENERIC_ERROR


def withdraw(knight_profile_id, tournament_id, discipline):
    try:
        with Session.begin() as session:
            repo, knight, t, td = _load(session, knight_profile_id, tournament_id, discipline)
            entry = repo.get_entry(td.id, knight.id) if knight and td else None
            if not entry:
                return None, f"You are not enrolled in {discipline}."
            if _is_closed(t, td):
                return None, "This discipline is over."
            repo.remove_entry(entry)
            return f"You withdrew from {discipline} at \"{t.name}\".", None
    except Exception:
        logger.exception("tournament_service.withdraw failed")
        return None, GENERIC_ERROR