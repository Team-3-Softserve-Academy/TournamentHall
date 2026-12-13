from sqlalchemy import Column, Integer, String, Date, Text, DateTime, ForeignKey, Boolean, CheckConstraint, text, UniqueConstraint
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from dotenv import load_dotenv
import os

load_dotenv()

DB_USER=os.getenv("DB_USER")
DB_PASS=os.getenv("DB_PASS")
DB_HOST=os.getenv("DB_HOST")
DB_PORT=os.getenv("DB_PORT")
DB_NAME=os.getenv("DB_NAME")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(
    DATABASE_URL,
    hide_parameters=True,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
Base=declarative_base()
Session=sessionmaker(engine)

class User(Base):
    __tablename__="users"
    __table_args__ = (
        CheckConstraint("role IN ('Lord', 'Knight', 'CommonFolk', 'Admin')", name="ck_users_role"),
    )
    
    id=Column(Integer, primary_key=True)
    login=Column(String(100), unique=True, nullable=False)
    password_hash=Column(String(255), nullable=False)
    role=Column(String(20), nullable=False)
    exiled_by=Column(ForeignKey("lords.id", name="fk_users_exiled_by", use_alter=True))

    @property
    def is_exiled(self):
        return self.exiled_by is not None

class LoginIp(Base):
    __tablename__="login_ips"
    __table_args__ = (
        UniqueConstraint("user_id", "ip", name="uq_login_ips_user_ip"),
    )

    id=Column(Integer, primary_key=True)
    user_id=Column(ForeignKey("users.id", name="fk_login_ips_user_id"), nullable=False)
    ip=Column(String(100), nullable=False, index=True)
    last_seen_at=Column(DateTime, nullable=False)

class House(Base):
    __tablename__="houses"

    id=Column(Integer, primary_key=True)
    name=Column(String(100), nullable=False, unique=True)
    motto=Column(String(200), nullable=False)
    head_id=Column(ForeignKey("lords.id", name="fk_houses_head_id", use_alter=True))
    recognized_at=Column(DateTime)

    head=relationship("Lord", foreign_keys=[head_id], post_update=True)

    @property
    def is_recognized(self):
        return self.recognized_at is not None

class HouseApproval(Base):
    __tablename__="house_approvals"
    __table_args__ = (
        UniqueConstraint("house_id", "lord_id", name="uq_house_approvals_house_lord"),
    )

    id=Column(Integer, primary_key=True)
    house_id=Column(ForeignKey("houses.id", name="fk_house_approvals_house_id"), nullable=False)
    lord_id=Column(ForeignKey("lords.id", name="fk_house_approvals_lord_id"), nullable=False)
    created_at=Column(DateTime, nullable=False)

class Lord(Base):
    __tablename__="lords"
    __table_args__ = (
        CheckConstraint("house_requested_at IS NULL OR house_id IS NOT NULL", name="ck_lords_request_has_house"),
    )

    id=Column(Integer, primary_key=True)
    full_name=Column(String(100), nullable=False)
    photo_url=Column(String(250))
    house_id=Column(ForeignKey("houses.id"))
    house = relationship("House", foreign_keys=[house_id])
    house_requested_at=Column(DateTime)

    user_id=Column(ForeignKey("users.id"), unique=True, nullable=False)

    @property
    def is_pending(self):
        return self.house_id is not None and self.house_requested_at is not None

    @property
    def is_member(self):
        return self.house_id is not None and self.house_requested_at is None

    @property
    def is_active(self):
        return self.is_member and self.house.is_recognized

ITEM_SLOTS = ("weapon", "armor")

class Item(Base):
    __tablename__="items"
    __table_args__ = (
        CheckConstraint("slot IN ('weapon', 'armor')", name="ck_items_slot"),
        CheckConstraint("stat IN ('strength', 'dexterity', 'protection')", name="ck_items_stat"),
        CheckConstraint("bonus BETWEEN 1 AND 5", name="ck_items_bonus"),
        CheckConstraint("price > 0", name="ck_items_price"),
    )

    id=Column(Integer, primary_key=True)
    name=Column(String(100), nullable=False, unique=True)
    slot=Column(String(10), nullable=False)
    stat=Column(String(20), nullable=False)
    bonus=Column(Integer, nullable=False)
    price=Column(Integer, nullable=False)

class Knight(Base):
    __tablename__="knights"
    __table_args__ = (
        CheckConstraint("strength BETWEEN 1 AND 20", name="ck_knights_strength"),
        CheckConstraint("dexterity BETWEEN 1 AND 20", name="ck_knights_dexterity"),
        CheckConstraint("protection BETWEEN 1 AND 20", name="ck_knights_protection"),
        CheckConstraint("house_requested_at IS NULL OR house_id IS NOT NULL", name="ck_knights_request_has_house"),
        CheckConstraint("gold >= 0", name="ck_knights_gold"),
    )

    id=Column(Integer, primary_key=True)
    full_name=Column(String(100), nullable=False)
    photo_url=Column(String(250))
    house_id=Column(ForeignKey("houses.id"))
    house=relationship("House")
    house_requested_at=Column(DateTime)
    strength=Column(Integer, nullable=False)
    dexterity=Column(Integer, nullable=False)
    protection=Column(Integer, nullable=False)
    key_hash=Column(String(100))
    key_last_updated=Column(DateTime)
    is_white_knight=Column(Boolean, nullable=False, default=False, server_default=text("false"))
    gold=Column(Integer, nullable=False, default=50, server_default=text("50"))
    weapon_item_id=Column(ForeignKey("items.id", name="fk_knights_weapon_item_id"))
    armor_item_id=Column(ForeignKey("items.id", name="fk_knights_armor_item_id"))
    weapon=relationship("Item", foreign_keys=[weapon_item_id])
    armor=relationship("Item", foreign_keys=[armor_item_id])

    user_id=Column(ForeignKey("users.id"), unique=True, nullable=False)

    @property
    def is_pending(self):
        return self.house_id is not None and self.house_requested_at is not None

    @property
    def is_member(self):
        return self.house_id is not None and self.house_requested_at is None
  
class CommonFolk(Base):
    __tablename__="commonfolks"

    id=Column(Integer, primary_key=True)
    full_name=Column(String(100), nullable=False)

    user_id=Column(ForeignKey("users.id"), unique=True, nullable=False)

DISCIPLINES = ("joust", "melee", "archery")
STAT_BY_DISCIPLINE = {"joust": "strength", "melee": "protection", "archery": "dexterity"}

class Tournament(Base):
    __tablename__="tournaments"

    id=Column(Integer, primary_key=True)
    name=Column(String(100), nullable=False)
    held_on=Column(Date, nullable=False)
    description=Column(Text, nullable=False)
    created_at=Column(DateTime, nullable=False)

    lord_id=Column(ForeignKey("lords.id", name="fk_tournaments_lord_id"), nullable=False)
    lord=relationship("Lord")
    disciplines=relationship("TournamentDiscipline", order_by="TournamentDiscipline.id", back_populates="tournament")

class TournamentDiscipline(Base):
    __tablename__="tournament_disciplines"
    __table_args__ = (
        CheckConstraint("discipline IN ('joust', 'melee', 'archery')", name="ck_tournament_disciplines_discipline"),
        UniqueConstraint("tournament_id", "discipline", name="uq_tournament_disciplines_discipline"),
    )

    id=Column(Integer, primary_key=True)
    tournament_id=Column(ForeignKey("tournaments.id", name="fk_tournament_disciplines_tournament_id"), nullable=False)
    discipline=Column(String(20), nullable=False)
    held_at=Column(DateTime)

    tournament = relationship("Tournament", back_populates="disciplines")
    entries = relationship("TournamentEntry", order_by="TournamentEntry.id", back_populates="tournament_discipline")

class TournamentEntry(Base):
    __tablename__="tournament_entries"
    __table_args__ = (
        UniqueConstraint("tournament_discipline_id", "knight_id", name="uq_tournament_entries_discipline_knight"),
        CheckConstraint("roll IS NULL OR roll BETWEEN 1 AND 20", name="ck_tournament_entries_roll"),
    )

    id=Column(Integer, primary_key=True)
    tournament_discipline_id=Column(
        ForeignKey("tournament_disciplines.id", name="fk_tournament_entries_tournament_discipline_id"), nullable=False)
    knight_id=Column(ForeignKey("knights.id", name="fk_tournament_entries_knight_id"), nullable=False)
    created_at=Column(DateTime, nullable=False)
    roll = Column(Integer)
    score = Column(Integer)
    is_winner = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    knight = relationship("Knight")
    tournament_discipline = relationship("TournamentDiscipline", back_populates="entries")
