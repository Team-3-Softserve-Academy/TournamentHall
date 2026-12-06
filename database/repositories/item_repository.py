from sqlalchemy import select
from database.models import Item


class ItemRepository:
    def __init__(self, session):
        self.session = session

    def get_all(self):
        return self.session.execute(
            select(Item).order_by(Item.slot.desc(), Item.price)
        ).scalars().all()

    def get_by_id(self, item_id):
        return self.session.get(Item, item_id)

    def get_by_name(self, name):
        return self.session.execute(select(Item).where(Item.name == name)).scalars().first()