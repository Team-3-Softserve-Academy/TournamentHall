import logging
from datetime import datetime, timezone
from app.services import GENERIC_ERROR
from app.services.auth_service import _resolve_lord_house
from app.services.photo_service import has_photo, save_photo
from app.utils.validators import (
    has_forbidden_chars, hash_password, verify_password, validate_password, parse_knight_stats,
)
from database.models import Session
from database.repositories.house_repository import HouseRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.user_repository import UserRepository
from database.repositories.lord_repository import LordRepository

logger = logging.getLogger(__name__)

MAX_LEN = 100


def _load(session, user_id):
    user_repo = UserRepository(session)
    user = user_repo.get_by_id(int(user_id))
    profile = user_repo.get_profile(user) if user else None
    return user_repo, user, profile

def _change_knight_house(session, knight, choice):
    if not choice:
        if knight.house_id is None:
            return None, "You have no house."
        was_pending = knight.is_pending
        KnightRepository(session).remove_from_house(knight)
        return ("Your request was cancelled." if was_pending else "You left your house."), None

    house = HouseRepository(session).get_by_id(int(choice)) if choice.isdigit() else None
    if not house or not house.is_recognized:
        return None, "Choose an existing house."
    if house.id == knight.house_id:
        return None, ("Your request is already pending." if knight.is_pending else "You are already in this house.")

    knight.house_id = house.id
    knight.house_requested_at = datetime.now(timezone.utc).replace(tzinfo=None)
    return f"Request to join {house.name} sent. A lord of the house has to approve it within 24 hours.", None

def _change_lord_house(session, lord, choice, data):
    if lord.house_id is not None and choice == str(lord.house_id):
        return None, ("Your request is already pending." if lord.is_pending else "You are already in this house.")
    if lord.house and lord.house.head_id == lord.id:
        return None, "You are the head of your house and can't leave it."

    if not choice:
        if lord.house_id is None:
            return None, "You have no house."
        was_pending = lord.is_pending
        LordRepository(session).remove_from_house(lord)
        return ("Your request was cancelled." if was_pending else "You left your house."), None

    house, err = _resolve_lord_house(HouseRepository(session), data)
    if err:
        return None, err

    lord.house_id = house.id
    if house.head_id is None:
        house.head_id = lord.id
        lord.house_requested_at = None
        note = "" if house.is_recognized else " It has to be recognized by heads of other houses."
        return f"You are now the head of {house.name}.{note}", None

    lord.house_requested_at = datetime.now(timezone.utc).replace(tzinfo=None)
    return f"Request to join {house.name} sent. The head of the house has to approve it.", None


def change_login(user_id, new_login, current_password):
    new_login = (new_login or "").strip()
    if not new_login or len(new_login) > MAX_LEN:
        return None, f"Login is required (up to {MAX_LEN} characters)."
    if has_forbidden_chars(new_login):
        return None, "Forbidden chars in login."
    try:
        with Session.begin() as session:
            user_repo, user, profile = _load(session, user_id)
            if not user:
                return None, GENERIC_ERROR
            if not verify_password(user.password_hash, current_password or ""):
                return None, "Current password is wrong."
            if new_login == user.login:
                return None, "This is already your login."
            if user_repo.is_user(new_login):
                return None, "This login is already taken."
            user.login = new_login
            return {"user_id": user.id, "profile_id": profile.id if profile else None, "login": user.login, "role": user.role}, None
    except Exception:
        logger.exception("profile_service.change_login failed")
        return None, GENERIC_ERROR


def change_password(user_id, current_password, new_password, confirm_password):
    new_password = new_password or ""
    if new_password != (confirm_password or ""):
        return None, "New passwords don't match."
    password_error = validate_password(new_password)
    if password_error:
        return None, password_error
    try:
        with Session.begin() as session:
            _, user, _ = _load(session, user_id)
            if not user:
                return None, GENERIC_ERROR
            if not verify_password(user.password_hash, current_password or ""):
                return None, "Current password is wrong."
            user.password_hash = hash_password(new_password)
            return "Password changed.", None
    except Exception:
        logger.exception("profile_service.change_password failed")
        return None, GENERIC_ERROR


def update_profile(user_id, data):
    full_name = (data.get("full_name") or "").strip()
    if not full_name or len(full_name) > MAX_LEN:
        return None, f"Full name is required (up to {MAX_LEN} characters)."
    if has_forbidden_chars(full_name):
        return None, "Forbidden chars in full name."
    try:
        with Session.begin() as session:
            _, user, profile = _load(session, user_id)
            if not profile:
                return None, GENERIC_ERROR

            if user.role == "Knight":
                stats, err = parse_knight_stats(data.get("strength"), data.get("dexterity"), data.get("protection"))
                if err:
                    return None, err
                profile.strength, profile.dexterity, profile.protection = stats
                profile.is_white_knight = data.get("is_white_knight") == "on"

            profile.full_name = full_name
            return "Profile updated.", None
    except Exception:
        logger.exception("profile_service.update_profile failed")
        return None, GENERIC_ERROR


def change_house(user_id, data):
    choice = (data.get("house_id") or "").strip()
    try:
        with Session.begin() as session:
            _, user, profile = _load(session, user_id)
            if not profile or user.role not in ("Lord", "Knight"):
                return None, "Only lords and knights have a house."

            if user.role == "Lord":
                return _change_lord_house(session, profile, choice, data)
            return _change_knight_house(session, profile, choice)
    except Exception:
        logger.exception("profile_service.change_house failed")
        return None, GENERIC_ERROR


def change_photo(user_id, photo):
    if not has_photo(photo):
        return None, "Choose a photo."
    try:
        with Session.begin() as session:
            _, user, profile = _load(session, user_id)
            if not profile or user.role not in ("Lord", "Knight"):
                return None, "Only lords and knights have a photo."
            photo_key, err = save_photo(photo)
            if err:
                return None, err
            profile.photo_url = photo_key
            return "Photo updated.", None
    except Exception:
        logger.exception("profile_service.change_photo failed")
        return None, GENERIC_ERROR
