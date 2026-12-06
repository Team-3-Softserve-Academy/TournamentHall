from database.models import Lord, User
from sqlalchemy import select
from sqlalchemy.orm import selectinload

class LordRepository:
    def __init__(self, session):
        self.session=session
        
    def create(
            self, 
            full_name, 
            login, 
            password_hash,
            photo_url,
            house_id,
            house_requested_at=None,
        ):  
        lord_user=User(
            login=login, 
            password_hash=password_hash,
            role="Lord"
        )
        self.session.add(lord_user)
        self.session.flush()

        lord_role=Lord(
            full_name=full_name,
            photo_url=photo_url,
            house_requested_at=house_requested_at,
            house_id=house_id,
            user_id=lord_user.id,
        )

        self.session.add(lord_role)
        self.session.flush()

        return lord_role

    def get_by_id(self, lord_id):
        result_lord=self.session.execute(
            select(Lord). \
            where(Lord.id==lord_id)
        ).scalars().first()

        return result_lord

    def get_all(self):
        return self.session.execute(
            select(Lord).options(selectinload(Lord.house))
        ).scalars().all()

    def get_pending_by_house(self, house_id):
        return self.session.execute(
            select(Lord)
            .where(Lord.house_id == house_id, Lord.house_requested_at.is_not(None))
            .order_by(Lord.house_requested_at)
        ).scalars().all()

    def approve_request(self, lord):
        lord.house_requested_at = None
        self.session.flush()

    def remove_from_house(self, lord):
        lord.house_requested_at = None
        lord.house_id = None
        self.session.flush()