"""add admin role

Revision ID: 1befbd8504d5
Revises: 7f68b611a562
Create Date: 2026-12-02 23:04:42.717906

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1befbd8504d5'
down_revision: Union[str, Sequence[str], None] = '7f68b611a562'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role", "users",
        "role IN ('Lord', 'Knight', 'CommonFolk', 'Admin')",
    )


def downgrade() -> None:
    # Fails while Admin users exist: delete them (and their login_ips) first.
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role", "users",
        "role IN ('Lord', 'Knight', 'CommonFolk')",
    )