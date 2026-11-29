import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.house_repository import HouseRepository

logger = logging.getLogger(__name__)

def get_all_houses():
    try:
        with Session() as session:
            houses = HouseRepository(session).get_all()
            return [
                {
                    "id": house.id,
                    "name": house.name,
                }
                for house in houses
            ], None
    except Exception:
        logger.exception("house_service.get_all_houses failed")
        return None, GENERIC_ERROR