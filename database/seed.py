"""
Demo data

Usage (from the repo root, after 'alembic upgrade head'):
    python -m database.seed
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.services.tournament_service import run_contest
from app.utils.validators import hash_password
from database.models import Session
from database.repositories.common_folk_repository import CommonFolkRepository
from database.repositories.item_repository import ItemRepository
from database.repositories.user_repository import UserRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.lord_repository import LordRepository
from database.repositories.house_repository import HouseRepository
from database.repositories.tournament_repository import TournamentRepository
from database.repositories.image_repository import ImageRepository

DEMO_PASSWORD = "12345678"
PHOTOS_DIR = Path(__file__).parent / "seed_photos"

HOUSES = [
    ("House Stark", "Winter is Coming"),
    ("House Lannister", "Hear Me Roar"),
    ("House Tyrell", "Growing Strong"),
    ("House Martell", "Unbowed Unbent Unbroken"),
    ("House Greyjoy", "We Do Not Sow"),
    ("House Baratheon", "Ours is the Fury"),
]

LORDS = [
    ("lord_eddard", "Eddard Stark", "House Stark"),
    ("lady_catelyn", "Catelyn Stark", "House Stark"),
    ("lord_robb", "Robb Stark", "House Stark"),
    ("lord_tywin", "Tywin Lannister", "House Lannister"),
    ("lord_mace", "Mace Tyrell", "House Tyrell"),
    ("lord_doran", "Doran Martell", "House Martell"),
    ("lord_balon", "Balon Greyjoy", "House Greyjoy"),
    ("lord_stannis", "Stannis Baratheon", "House Baratheon"),
]

UNRECOGNIZED_HOUSES = {"House Baratheon"}
HOUSE_APPROVALS = [("House Baratheon", "lord_eddard")]
PENDING_LORDS = {"lord_robb"}

KNIGHTS = [
    ("knight_jory", "Ser Jory Cassel", "House Stark", (13, 12, 14), False),
    ("knight_jaime", "Ser Jaime Lannister", "House Lannister", (18, 17, 16), False),
    ("knight_loras", "Ser Loras Tyrell", "House Tyrell", (12, 18, 11), False),
    ("knight_oberyn", "Oberyn Martell", "House Martell", (15, 19, 10), False),
    ("knight_brienne", "Brienne of Tarth", None, (17, 12, 18), False),
    ("knight_barristan", "Ser Barristan Selmy", None, (16, 15, 17), True),
]

KNIGHT_ITEMS = {
    "knight_jaime": ["Valyrian Steel Sword", "Plate Armor"],
    "knight_loras": ["Tourney Lance"],
    "knight_oberyn": ["Dornish Bow"],
}

COMMON_FOLK = [
    ("folk_hotpie", "Hot Pie"),
    ("folk_gendry", "Gendry"),
]

TOURNAMENTS = [
    ("Tourney of the Hand", "lord_eddard", 7,
     "A joust and a melee in honour of the new Hand of the King.",
     {"joust": ["knight_jory", "knight_jaime", "knight_loras", "knight_barristan"],
      "melee": ["knight_jaime", "knight_brienne"]}),
    ("Melee at Highgarden", "lord_mace", 14,
     "Open melee in the gardens of Highgarden.",
     {"melee": ["knight_loras", "knight_brienne", "knight_oberyn"]}),
    ("Archery at Casterly Rock", "lord_tywin", 21,
     "Archery contest under the Rock. No participants yet.",
     {"archery": []}),
    ("Tourney at Harrenhal", "lord_tywin", -3,
     "A tourney that is already over.",
     {"joust": ["knight_jaime", "knight_barristan"], "archery": ["knight_oberyn", "knight_loras"]}),
]

def seed():
    houses_created, users_created, users_skipped, tournaments_created = 0, 0, 0, 0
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
                house_requested_at=datetime.now(timezone.utc).replace(tzinfo=None) if login in PENDING_LORDS else None,
            )
            users_created += 1

        def profile_id(login):
            return user_repo.get_profile(user_repo.get_by_login(login)).id

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for login, _, house_name in LORDS:
            house = house_repo.get_by_id(house_ids[house_name])
            if house.head_id is None:
                house.head_id = profile_id(login)
            if house.recognized_at is None and house_name not in UNRECOGNIZED_HOUSES:
                house.recognized_at = now

        for house_name, lord_login in HOUSE_APPROVALS:
            lord_id = profile_id(lord_login)
            if house_ids[house_name] not in house_repo.get_approved_house_ids(lord_id):
                house_repo.add_approval(house_ids[house_name], lord_id)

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

        tournament_repo = TournamentRepository(session)
        today = datetime.now(timezone.utc).date()
        for name, lord_login, days, description, entries in TOURNAMENTS:
            if tournament_repo.get_by_name(name):
                continue
            tournament = tournament_repo.create(
                profile_id(lord_login), name, today + timedelta(days=days), list(entries), description,
            )
            for td in tournament.disciplines:
                for knight_login in entries[td.discipline]:
                    tournament_repo.add_entry(td.id, profile_id(knight_login))
            tournaments_created += 1

        item_repo = ItemRepository(session)
        for login, item_names in KNIGHT_ITEMS.items():
            knight = user_repo.get_profile(user_repo.get_by_login(login))
            for item_name in item_names:
                item = item_repo.get_by_name(item_name)
                if item and getattr(knight, f"{item.slot}_item_id") is None:
                    setattr(knight, f"{item.slot}_item_id", item.id)

        session.flush()
        session.expire_all()
        for tournament in tournament_repo.get_all():
            if tournament.held_on >= today:
                continue
            for td in tournament.disciplines:
                if td.held_at is None and len(td.entries) >= 2:
                    run_contest(td)

    print(f"Houses: {houses_created} created, {len(HOUSES) - houses_created} already existed")
    print(f"Users:  {users_created} created, {users_skipped} already existed")
    print(f"All demo accounts use the password: {DEMO_PASSWORD}")
    print(f"Tournaments: {tournaments_created} created, {len(TOURNAMENTS) - tournaments_created} already existed")

def seed_photos():
    linked = 0
    logins = [login for login, *_ in LORDS] + [login for login, *_ in KNIGHTS]
    storage = ImageRepository()

    with Session.begin() as session:
        user_repo = UserRepository(session)
        for login in logins:
            user = user_repo.get_by_login(login)
            profile = user_repo.get_profile(user) if user else None
            path = PHOTOS_DIR / f"{login}.png"
            if not profile or profile.photo_url or not path.exists():
                continue
            try:
                key, err = storage.putImageByURL(path.read_bytes(), "image/png", f"photos/seed/{login}.png")
            except Exception as e:
                key, err = None, str(e)
            if err:
                print(f"Photos: object storage is unavailable ({err}); the remaining photos are skipped")
                break
            profile.photo_url = key
            linked += 1

    print(f"Photos: {linked} linked")

if __name__ == "__main__":
    seed()
    seed_photos()