from database.models import Knight, CommonFolk, Lord, User
from sqlalchemy import select

PROFILE_MODELS = {"Lord": Lord, "Knight": Knight, "CommonFolk": CommonFolk}

class UserRepository():
    def __init__(self, session):
        self.session=session
        
    def is_user(self, login):
        is_user_exists=False

        result_user=self.session.execute(
            select(User). \
            where(User.login==login)
        )
        if(result_user.scalars().first()):
            is_user_exists=True

        return is_user_exists

    def get_by_login(self, login):
        return self.session.execute(
            select(User).where(User.login==login)
        ).scalars().first()

    def get_profile(self, user):
        model = PROFILE_MODELS.get(user.role)
        if model is None:
            return None
        return self.session.execute(
            select(model).where(model.user_id == user.id)
        ).scalars().first()

    def get_by_id(self, user_id):
        return self.session.get(User, user_id)

    def exile(self, user_id, lord_id):
        user = self.get_by_id(user_id)
        user.exiled_by = lord_id
        self.session.flush()

    def release(self, user):
        user.exiled_by = None
        self.session.flush()

    def create_admin(self, login, password_hash):
        user = User(login=login, password_hash=password_hash, role="Admin")
        self.session.add(user)
        self.session.flush()
        return user