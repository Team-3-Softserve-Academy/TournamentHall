"""add lord join requests

Revision ID: fd55137208b4
Revises: 1ee2610b1ef5
Create Date: 2026-12-07 00:07:28.961537

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fd55137208b4'
down_revision: Union[str, Sequence[str], None] = '1ee2610b1ef5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('lords', sa.Column('house_requested_at', sa.DateTime(), nullable=True))
    op.alter_column('lords', 'house_id', existing_type=sa.INTEGER(), nullable=True)
    op.create_check_constraint(
        "ck_lords_request_has_house", "lords",
        "house_requested_at IS NULL OR house_id IS NOT NULL",
    )


def downgrade() -> None:
    op.drop_constraint("ck_lords_request_has_house", "lords", type_="check")
    op.alter_column('lords', 'house_id', existing_type=sa.INTEGER(), nullable=False)
    op.drop_column('lords', 'house_requested_at')
