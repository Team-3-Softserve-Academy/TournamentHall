from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from database.models import Tournament, TournamentEntry, Lord, Knight


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TournamentRepository:
    def __init__(self, session):
        self.session = session

    def create(self, lord_id, name, held_on, discipline, description):
        tournament = Tournament(
            lord_id=lord_id, name=name, held_on=held_on, discipline=discipline,
            description=description, created_at=_now(),
        )
        self.session.add(tournament)
        self.session.flush()
        return tournament

    def get_all(self):
        return self.session.execute(
            select(Tournament)
            .options(selectinload(Tournament.lord).selectinload(Lord.house),
                     selectinload(Tournament.entries))
            .order_by(Tournament.held_on, Tournament.id)
        ).scalars().all()

    def get_with_participants(self, tournament_id):
        return self.session.execute(
            select(Tournament)
            .where(Tournament.id == tournament_id)
            .options(selectinload(Tournament.lord).selectinload(Lord.house),
                     selectinload(Tournament.entries).selectinload(TournamentEntry.knight).selectinload(Knight.house))
        ).scalars().first()

    def get_by_id(self, tournament_id):
        return self.session.get(Tournament, tournament_id)

    def get_entry(self, tournament_id, knight_id):
        return self.session.execute(
            select(TournamentEntry).where(
                TournamentEntry.tournament_id == tournament_id,
                TournamentEntry.knight_id == knight_id,
            )
        ).scalars().first()

    def add_entry(self, tournament_id, knight_id):
        entry = TournamentEntry(tournament_id=tournament_id, knight_id=knight_id, created_at=_now())
        self.session.add(entry)
        self.session.flush()
        return entry

    def remove_entry(self, entry):
        self.session.delete(entry)
        self.session.flush()

    def get_by_name(self, name):
        return self.session.execute(
            select(Tournament).where(Tournament.name == name)
        ).scalars().first()