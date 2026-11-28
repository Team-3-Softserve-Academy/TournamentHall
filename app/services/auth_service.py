import logging
from app.services import GENERIC_ERROR
from app.utils.validators import has_forbidden_chars, hash_password, parse_knight_stats, verify_password, validate_password
from database.models import Session
from database.repositories.common_folk_repository import CommonFolkRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


def register_user(data: dict):
    role = (data.get('role') or "").strip()
    login = (data.get('login') or "").strip()
    password = data.get('password') or ""
    full_name = (data.get("full_name") or "").strip()

    if not login or not password:
        return None, "Login and password are required."

    if role not in ("Lord", "Knight", "CommonFolk"):
        return None, "Role must be Lord or Knight or CommonFolk."

    if has_forbidden_chars(login):
        return None, "Forbidden chars in login."

    password_error = validate_password(password)
    if password_error:
        return None, password_error

    if not full_name:
        return None, "Full name cannot be empty."
    if has_forbidden_chars(full_name):
        return None, "Forbidden chars in full name."

    try:
        with Session.begin() as session:
            user_repo = UserRepository(session)

            if user_repo.is_user(login):
                return None, "User already exists."

            hashed_password = hash_password(password)

            #TODO ROOT-63: Photo upload

            if role == "CommonFolk":
                profile = CommonFolkRepository(session).create(full_name=full_name, login=login, password_hash=hashed_password)

            elif role == "Lord":
                house = (data.get("house") or "").strip()

                if not house:
                    return None, "House cannot be empty."
                if has_forbidden_chars(house):
                    return None, "Forbidden chars in house."

                profile = LordRepository(session).create(full_name=full_name, house=house, login=login, password_hash=hashed_password, photo_url=None)

            elif role == "Knight":
                house = (data.get("house") or "").strip()
                motto = (data.get("motto") or "").strip()
                is_white_knight = (data.get("is_white_knight") == "on")

                if not house:
                    return None, "House cannot be empty."
                if has_forbidden_chars(house):
                    return None, "Forbidden chars in house."
                if has_forbidden_chars(motto):
                    return None, "Forbidden chars in motto."

                stats, err = parse_knight_stats(data.get("strength"), data.get("dexterity"), data.get("protection"))
                if err:
                    return None, err
                strength, dexterity, protection = stats
                profile = KnightRepository(session).create(
                    full_name=full_name,
                    login=login,
                    strength=strength,
                    dexterity=dexterity,
                    protection=protection,
                    house=house,
                    motto=motto,
                    photo_url=None,
                    password_hash=hashed_password,
                    is_white_knight=is_white_knight,
                )

            return {"user_id": profile.user_id, "profile_id": profile.id, "login": login, "role": role}, None

    except Exception:
        logger.exception("auth_service.register_user failed")
        return None, GENERIC_ERROR


def authenticate_user(login, password):
    login = (login or "").strip()

    if not login or not password:
        return None, "Login and password are required."

    try:
        with Session() as session:
            user_repo = UserRepository(session)
            user = user_repo.get_by_login(login)

            if not user or not verify_password(user.password_hash, password):
                return None, "Invalid login or password."

            profile = user_repo.get_profile(user)

            if not profile:
                logger.error("User %s has no %s profile", user.id, user.role)
                return None, GENERIC_ERROR

            return {
                "user_id": user.id,
                "profile_id": profile.id,
                "login": user.login,
                "role": user.role,
            }, None

    except Exception:
        logger.exception("auth_service.authenticate_user failed")
        return None, GENERIC_ERROR