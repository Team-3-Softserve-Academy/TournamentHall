import logging
from app.services import GENERIC_ERROR
from database.models import Session
from database.repositories.house_repository import HouseRepository
from database.repositories.knight_repository import KnightRepository
from database.repositories.tournament_repository import TournamentRepository

logger = logging.getLogger(__name__)


def get_home_stats():
    try:
        with Session() as session:
            return {
                "knights": KnightRepository(session).count(),
                "houses": HouseRepository(session).count_recognized(),
                "tournaments": TournamentRepository(session).count(),
            }, None
    except Exception:
        logger.exception("home_service.get_home_stats failed")
        return None, GENERIC_ERROR