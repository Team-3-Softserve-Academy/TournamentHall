import logging
from datetime import datetime, timezone
from app.services import GENERIC_ERROR
from app.utils.validators import has_forbidden_chars, hash_password, parse_knight_stats, verify_password, validate_password
from database.models import Session
from database.repositories.common_folk_repository import CommonFolkRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.user_repository import UserRepository
from app.services.photo_service import has_photo, save_photo
from database.repositories.house_repository import HouseRepository
from database.repositories.login_ip_repository import LoginIpRepository

logger = logging.getLogger(__name__)


def _resolve_lord_house(house_repo, data):
    choice = (data.get("house_id") or "").strip()

    if choice == "new":
        name = (data.get("new_house_name") or "").strip()
        motto = (data.get("new_house_motto") or "").strip()

        if not name or not motto:
            return None, "House name and motto are required."
        if has_forbidden_chars(name) or has_forbidden_chars(motto):
            return None, "Forbidden chars in house name or motto."
        if house_repo.get_by_name(name):
            return None, "House already exists. Choose it from the list."
        return house_repo.create(name, motto), None

    if choice.isdigit():
        house = house_repo.get_by_id(int(choice))
        if house and house.is_recognized:
            return house, None

    return None, "Choose an existing house or create a new one."

class _PhotoUploadFailed(Exception):
    pass

def register_user(data: dict, photo=None):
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

            if role == "CommonFolk":
                profile = CommonFolkRepository(session).create(full_name=full_name, login=login, password_hash=hashed_password)

            elif role == "Lord":
                house, err = _resolve_lord_house(HouseRepository(session), data)
                if err:
                    return None, err

                requested_at = datetime.now(timezone.utc).replace(tzinfo=None) if house.head_id else None

                profile = LordRepository(session).create(
                    full_name=full_name, login=login, password_hash=hashed_password,
                    photo_url=None, house_id=house.id, house_requested_at=requested_at,
                )

                if house.head_id is None:
                    house.head_id = profile.id

            elif role == "Knight":
                choice = (data.get("house_id") or "").strip()
                house_id = None
                if choice:
                    house = HouseRepository(session).get_by_id(int(choice)) if choice.isdigit() else None
                    if not house or not house.is_recognized:
                        return None, "Choose an existing house."
                    house_id = house.id

                is_white_knight = (data.get("is_white_knight") == "on")

                stats, err = parse_knight_stats(data.get("strength"), data.get("dexterity"), data.get("protection"))
                if err:
                    return None, err
                strength, dexterity, protection = stats

                requested_at = datetime.now(timezone.utc).replace(tzinfo=None) if house_id else None

                profile = KnightRepository(session).create(
                    full_name=full_name,
                    login=login,
                    strength=strength,
                    dexterity=dexterity,
                    protection=protection,
                    photo_url=None,
                    house_id=house_id,
                    password_hash=hashed_password,
                    is_white_knight=is_white_knight,
                    house_requested_at=requested_at,
                )

            if role in ("Lord", "Knight") and has_photo(photo):
                photo_key, err = save_photo(photo)
                if err:
                    raise _PhotoUploadFailed(err)
                profile.photo_url = photo_key

            return {"user_id": profile.user_id, "profile_id": profile.id, "login": login, "role": role}, None

    except _PhotoUploadFailed as e:
        return None, str(e)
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

            if not profile and user.role != "Admin":
                logger.error("User %s has no %s profile", user.id, user.role)
                return None, GENERIC_ERROR

            return {
                "user_id": user.id,
                "profile_id": profile.id if profile else None,
                "login": user.login,
                "role": user.role,
                "exiled": user.is_exiled,
            }, None

    except Exception:
        logger.exception("auth_service.authenticate_user failed")
        return None, GENERIC_ERROR


def record_login_ip(user_id, ip):
    if not ip:
        return
    try:
        with Session.begin() as session:
            LoginIpRepository(session).record(user_id=user_id, ip=ip)
    except Exception:
        logger.exception("auth_service.record_login_ip failed")