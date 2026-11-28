from database.models import House
from sqlalchemy import select, func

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
