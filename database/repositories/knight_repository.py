from sqlalchemy.orm import selectinload
from database.models import Knight, User
from sqlalchemy import select, func

class KnightRepository:
    def __init__(self, session):
        self.session=session
        
    def create(
            self, 
            full_name, 
            login, 
            password_hash,
            photo_url,
            house_id,
            strength,
            protection,
            dexterity,
            is_white_knight,
            house_requested_at=None,
        ):
        knight_user=User(
            login=login, 
            password_hash=password_hash,
            role="Knight"
        )
        self.session.add(knight_user)
        self.session.flush()

        knight_role=Knight(
            full_name=full_name, 
            photo_url=photo_url,
            house_id=house_id,
            strength=strength,
            protection=protection,
            dexterity=dexterity,
            user_id=knight_user.id,
            is_white_knight=is_white_knight,
            house_requested_at=house_requested_at,
        )

        self.session.add(knight_role)
        self.session.flush()

        return knight_role

    def get_by_id(self, knight_id):
        result_knight=self.session.execute(
            select(Knight). \
            where(Knight.id==knight_id)
        ).scalars().first()

        return result_knight

    def get_all(self):
        return self.session.execute(
            select(Knight).options(selectinload(Knight.house))
        ).scalars().all()

    def update_key(self, knight_id, key_hash, updated_at):
        knight = self.get_by_id(knight_id)
        knight.key_hash=key_hash
        knight.key_last_updated=updated_at

        self.session.flush()

        return knight

    def consume_key(self, knight_id):
        knight = self.get_by_id(knight_id)
        if not knight:
            return None

        knight.key_hash=None
        self.session.flush()

        return knight

    def get_pending_by_house(self, house_id):
        return self.session.execute(
            select(Knight)
            .where(Knight.house_id == house_id, Knight.house_requested_at.isnot(None))
            .order_by(Knight.house_requested_at)
        ).scalars().all()

    def approve_request(self, knight):
        knight.house_requested_at = None
        self.session.flush()

    def remove_from_house(self, knight):
        knight.house_requested_at = None
        knight.house_id = None
        self.session.flush()

    def get_exiled_by(self, lord_id):
        return self.session.execute(
            select(Knight)
            .join(User, Knight.user_id == User.id)
            .where(User.exiled_by == lord_id)
            .order_by(Knight.full_name)
        ).scalars().all()

    def get_for_update(self, knight_id):
        return self.session.execute(
            select(Knight).where(Knight.id == knight_id).with_for_update()
        ).scalars().first()

    def count(self):
        return self.session.execute(
            select(func.count()).select_from(Knight)
        ).scalar_one()