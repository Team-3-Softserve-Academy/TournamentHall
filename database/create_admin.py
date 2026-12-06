import sys
from getpass import getpass
from app.utils.validators import has_forbidden_chars, hash_password, validate_password
from database.models import Session
from database.repositories.user_repository import UserRepository

def main():
    login = input("Admin login: ").strip()
    if not login or len(login) > 100 or has_forbidden_chars(login):
        sys.exit("Invalid login.")

    password = getpass("Password: ")
    error = validate_password(password)
    if error:
        sys.exit(error)
    if password != getpass("Repeat password: "):
        sys.exit("Passwords do not match.")

    with Session.begin() as session:
        repo = UserRepository(session)
        if repo.is_user(login):
            sys.exit("This login is already in use.")
        repo.create_admin(login, hash_password(password))

    print(f"Admin '{login}' created.")

if __name__ == "__main__":
    main()