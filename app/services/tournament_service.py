import logging
from datetime import date, datetime, timezone
from app.services import GENERIC_ERROR
from database.models import Session, DISCIPLINES
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.tournament_repository import TournamentRepository
import secrets
from database.models import Session, DISCIPLINES, STAT_BY_DISCIPLINE

logger = logging.getLogger(__name__)

NAME_MAX = 100
DESCRIPTION_MAX = 1000
MIN_PARTICIPANTS = 2
WIN_REWARD = 100
PARTICIPATION_REWARD = 10


def _d20():
    return secrets.randbelow(20) + 1


def equipment_bonus(knight, stat):
    return sum(item.bonus for item in (knight.weapon, knight.armor) if item and item.stat == stat)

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


def get_tournament(tournament_id, current_knight_id=None, current_lord_id=None):
    try:
        with Session() as session:
            t = TournamentRepository(session).get_with_participants(int(tournament_id))
            if not t:
                return None, None
            is_owner = current_lord_id is not None and t.lord_id == int(current_lord_id)
            data = _summary(t)
            data["disciplines"] = []
            for d in t.disciplines:
                held = d.held_at is not None
                entries = sorted(d.entries, key=lambda e: (not e.is_winner, -e.score)) if held else d.entries
                data["disciplines"].append({
                    "discipline": d.discipline,
                    "stat": STAT_BY_DISCIPLINE[d.discipline],
                    "held": held,
                    "held_at": d.held_at.strftime("%d %b %Y %H:%M UTC") if held else None,
                    "can_hold": is_owner and not held and t.held_on <= today() and len(d.entries) >= MIN_PARTICIPANTS,
                    "is_enrolled": any(e.knight_id == current_knight_id for e in d.entries),
                    "participants": [
                        {
                            "full_name": e.knight.full_name,
                            "house": e.knight.house.name if e.knight.is_member else None,
                            "photo_url": e.knight.photo_url,
                            "roll": e.roll,
                            "score": e.score,
                            "is_winner": e.is_winner,
                            "reward": (WIN_REWARD if e.is_winner else PARTICIPATION_REWARD) if held else None,
                        }
                        for e in entries
                    ],
                })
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

def run_contest(td):
    stat = STAT_BY_DISCIPLINE[td.discipline]
    for e in td.entries:
        e.roll = _d20()
        e.score = e.roll + getattr(e.knight, stat) + equipment_bonus(e.knight, stat)
        e.is_winner = False

    best = max(e.score for e in td.entries)
    leaders = [e for e in td.entries if e.score == best]
    while len(leaders) > 1:
        tie_rolls = {e.id: _d20() for e in leaders}
        top = max(tie_rolls.values())
        leaders = [e for e in leaders if tie_rolls[e.id] == top]

    leaders[0].is_winner = True
    for e in td.entries:
        e.knight.gold += WIN_REWARD if e.is_winner else PARTICIPATION_REWARD
    td.held_at = datetime.now(timezone.utc).replace(tzinfo=None)
    return leaders[0]


def hold_discipline(lord_profile_id, tournament_id, discipline):
    try:
        with Session.begin() as session:
            repo = TournamentRepository(session)
            lord = LordRepository(session).get_by_id(int(lord_profile_id))
            t = repo.get_by_id(int(tournament_id))
            td = repo.get_discipline(t.id, discipline, for_update=True) if t else None

            if not td:
                return None, "Tournament or discipline not found."
            if not lord or not lord.is_active or t.lord_id != lord.id:
                return None, "Only the lord who proclaimed the tournament can hold it."
            if td.held_at is not None:
                return None, f"{discipline.capitalize()} has already been held."
            if t.held_on > today():
                return None, "The tournament hasn't started yet."
            if len(td.entries) < MIN_PARTICIPANTS:
                return None, f"At least {MIN_PARTICIPANTS} knights are needed to hold {discipline}."

            winner = run_contest(td)
            return f"{winner.knight.full_name} wins the {discipline}.", None
    except Exception:
        logger.exception("tournament_service.hold_discipline failed")
        return None, GENERIC_ERROR