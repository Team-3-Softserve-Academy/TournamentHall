"""
Demo data

Usage (from the repo root, after 'alembic upgrade head'):
    python -m database.seed
"""

from app.utils.validators import hash_password
from database.models import Session
from database.repositories.common_folk_repository import CommonFolkRepository
from database.repositories.user_repository import UserRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.house_repository import HouseRepository

DEMO_PASSWORD = "12345678"

HOUSES = [
    ("House Stark", "Winter is Coming"),
    ("House Lannister", "Hear Me Roar"),
    ("House Tyrell", "Growing Strong"),
    ("House Martell", "Unbowed Unbent Unbroken"),
    ("House Greyjoy", "We Do Not Sow"),
]

LORDS = [
    ("lord_eddard", "Eddard Stark", "House Stark"),
    ("lady_catelyn", "Catelyn Stark", "House Stark"),
    ("lord_tywin", "Tywin Lannister", "House Lannister"),
    ("lord_mace", "Mace Tyrell", "House Tyrell"),
    ("lord_doran", "Doran Martell", "House Martell"),
    ("lord_balon", "Balon Greyjoy", "House Greyjoy"),
]

KNIGHTS = [
    ("knight_jory", "Ser Jory Cassel", "House Stark", (13, 12, 14), False),
    ("knight_jaime", "Ser Jaime Lannister", "House Lannister", (18, 17, 16), False),
    ("knight_loras", "Ser Loras Tyrell", "House Tyrell", (12, 18, 11), False),
    ("knight_oberyn", "Oberyn Martell", "House Martell", (15, 19, 10), False),
    ("knight_brienne", "Brienne of Tarth", None, (17, 12, 18), False),
    ("knight_barristan", "Ser Barristan Selmy", None, (16, 15, 17), True),
]

COMMON_FOLK = [
    ("folk_hotpie", "Hot Pie"),
    ("folk_gendry", "Gendry"),
]

def seed():
    houses_created, users_created, users_skipped = 0, 0, 0
    with Session.begin() as session:
        house_repo = HouseRepository(session)
        user_repo = UserRepository(session)

        house_ids = {}
        for name, motto in HOUSES:
            house = house_repo.get_by_name(name)
            if not house:
                house = house_repo.create(name, motto)
                houses_created += 1
            house_ids[name] = house.id

        for login, full_name, house_name in LORDS:
            if user_repo.is_user(login):
                users_skipped += 1
                continue
            LordRepository(session).create(
                full_name=full_name,
                login=login,
                password_hash=hash_password(DEMO_PASSWORD),
                photo_url=None,
                house_id=house_ids[house_name],
            )
            users_created += 1

        for login, full_name, house_name, (strength, dexterity, protection), is_white in KNIGHTS:
            if user_repo.is_user(login):
                users_skipped += 1
                continue
            KnightRepository(session).create(
                full_name=full_name,
                login=login,
                password_hash=hash_password(DEMO_PASSWORD),
                photo_url=None,
                house_id=house_ids[house_name] if house_name else None,
                strength=strength,
                dexterity=dexterity,
                protection=protection,
                is_white_knight=is_white,
            )
            users_created += 1

        for login, full_name in COMMON_FOLK:
            if user_repo.is_user(login):
                users_skipped += 1
                continue
            CommonFolkRepository(session).create(
                full_name=full_name,
                login=login,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            users_created += 1

    print(f"Houses: {houses_created} created, {len(HOUSES) - houses_created} already existed")
    print(f"Users:  {users_created} created, {users_skipped} already existed")
    print(f"All demo accounts use the password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    seed()