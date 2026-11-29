from datetime import datetime, timezone
from sqlalchemy import select
from database.models import LoginIp

class LoginIpRepository():
    def __init__(self, session):
        self.session = session

    def record(self, user_id, ip):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        entry = self.session.execute(
            select(LoginIp).where(LoginIp.user_id == user_id, LoginIp.ip == ip)
        ).scalars().first()

        if entry:
            entry.last_seen_at = now
        else:
            self.session.add(LoginIp(user_id=user_id, ip=ip, last_seen_at=now))
        self.session.flush()