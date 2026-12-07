"""
Delete ALL application data (users, profiles, houses) but keep the schema and migrations.

Usage (from the repo root):
    python -m database.clear_data          # asks for confirmation
    python -m database.clear_data --yes    # no question, for scripts

Local development only. Afterwards fill the DB again with `python -m database.seed`.
"""
import sys

from sqlalchemy import text

from database.models import DB_HOST, DB_NAME, Session

TABLES = "users, lords, knights, commonfolks, houses, login_ips, tournaments, tournament_entries, house_approvals, tournament_disciplines"


def clear_data():
    with Session.begin() as session:
        session.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    print(f"Cleared: {TABLES}")


if __name__ == "__main__":
    if "--yes" not in sys.argv:
        answer = input(f"Delete ALL data in '{DB_NAME}' on {DB_HOST}? Type 'yes' to continue: ")
        if answer.strip().lower() != "yes":
            print("Cancelled.")
            sys.exit(1)
    clear_data()
