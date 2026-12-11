from datetime import datetime, timezone
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from database.models import Tournament, TournamentDiscipline, TournamentEntry, Lord, Knight


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TournamentRepository:
    def __init__(self, session):
        self.session = session

    def create(self, lord_id, name, held_on, disciplines, description):
        tournament = Tournament(
            lord_id=lord_id, name=name, held_on=held_on, description=description, created_at=_now(),
            disciplines=[TournamentDiscipline(discipline=d) for d in disciplines],
        )
        self.session.add(tournament)
        self.session.flush()
        return tournament

    def get_all(self):
        return self.session.execute(
            select(Tournament)
            .options(selectinload(Tournament.lord).selectinload(Lord.house),
                     selectinload(Tournament.disciplines).selectinload(TournamentDiscipline.entries))
            .order_by(Tournament.held_on, Tournament.id)
        ).scalars().all()

    def get_with_participants(self, tournament_id):
        return self.session.execute(
            select(Tournament)
            .where(Tournament.id == tournament_id)
            .options(selectinload(Tournament.lord).selectinload(Lord.house),
                     selectinload(Tournament.disciplines)
                     .selectinload(TournamentDiscipline.entries)
                     .selectinload(TournamentEntry.knight)
                     .selectinload(Knight.house))
        ).scalars().first()

    def get_by_id(self, tournament_id):
        return self.session.get(Tournament, tournament_id)

    def get_discipline(self, tournament_id, discipline, for_update=False):
        query = select(TournamentDiscipline).where(
            TournamentDiscipline.tournament_id == tournament_id,
            TournamentDiscipline.discipline == discipline,
        )
        if for_update:
            query = query.with_for_update()
        return self.session.execute(query).scalars().first()

    def get_entry(self, tournament_discipline_id, knight_id):
        return self.session.execute(
            select(TournamentEntry).where(
                TournamentEntry.tournament_discipline_id == tournament_discipline_id,
                TournamentEntry.knight_id == knight_id,
            )
        ).scalars().first()

    def add_entry(self, tournament_discipline_id, knight_id):
        entry = TournamentEntry(tournament_discipline_id=tournament_discipline_id, knight_id=knight_id, created_at=_now())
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

    def get_entries_by_knight(self, knight_id):
        return self.session.execute(
            select(TournamentEntry)
            .join(TournamentEntry.tournament_discipline)
            .join(TournamentDiscipline.tournament)
            .where(TournamentEntry.knight_id == knight_id)
            .options(selectinload(TournamentEntry.tournament_discipline).selectinload(TournamentDiscipline.tournament))
            .order_by(Tournament.held_on.desc(), TournamentDiscipline.id)
        ).scalars().all()

    def count(self):
        return self.session.execute(
            select(func.count()).select_from(Tournament)
        ).scalar_one()