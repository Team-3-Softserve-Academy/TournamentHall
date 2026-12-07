from datetime import datetime, timezone
from database.models import House, HouseApproval
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

class HouseRepository:
    def __init__(self, session):
        self.session = session

    def get_all(self):
        return self.session.execute(
            select(House).order_by(House.name)
        ).scalars().all()

    def get_by_id(self, house_id):
        return self.session.get(House, house_id)

    def get_by_name(self, name):
        return self.session.execute(
            select(House).where(func.lower(House.name) == name.lower())
        ).scalars().first()

    def create(self, name, motto):
        house=House(name=name, motto=motto)
        self.session.add(house)
        self.session.flush()
        return house

    def get_recognized(self):
        return self.session.execute(
            select(House).where(House.recognized_at.is_not(None)).order_by(House.name)
        ).scalars().all()

    def get_unrecognized(self):
        return self.session.execute(
            select(House).where(House.recognized_at.is_(None))
            .options(selectinload(House.head)).order_by(House.name)
        ).scalars().all()

    def count_recognized(self):
        return self.session.execute(
            select(func.count()).select_from(House).where(House.recognized_at.is_not(None))
        ).scalar_one()

    def recognize(self, house):
        house.recognized_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.session.flush()

    def add_approval(self, house_id, lord_id):
        self.session.add(HouseApproval(
            house_id=house_id, lord_id=lord_id,
            created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        ))
        self.session.flush()

    def count_approvals(self, house_id):
        return self.session.execute(
            select(func.count()).select_from(HouseApproval).where(HouseApproval.house_id == house_id)
        ).scalar_one()

    def approval_counts(self):
        rows = self.session.execute(
            select(HouseApproval.house_id, func.count()).group_by(HouseApproval.house_id)
        ).all()
        return dict(rows)

    def get_approved_house_ids(self, lord_id):
        return set(self.session.execute(
            select(HouseApproval.house_id).where(HouseApproval.lord_id == lord_id)
        ).scalars())
