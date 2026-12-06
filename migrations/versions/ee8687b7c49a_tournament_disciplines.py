"""tournament disciplines

Revision ID: ee8687b7c49a
Revises: fd55137208b4
Create Date: 2026-12-07 00:40:24.618156

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ee8687b7c49a'
down_revision: Union[str, Sequence[str], None] = 'fd55137208b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tournament_disciplines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tournament_id", sa.Integer(), nullable=False),
        sa.Column("discipline", sa.String(length=20), nullable=False),
        sa.Column("held_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("discipline IN ('joust', 'melee', 'archery')", name="ck_tournament_disciplines_discipline"),
        sa.ForeignKeyConstraint(["tournament_id"], ["tournaments.id"], name="fk_tournament_disciplines_tournament_id"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tournament_id", "discipline", name="uq_tournament_disciplines_discipline"),
    )
    op.execute("""
        INSERT INTO tournament_disciplines (tournament_id, discipline)
        SELECT id, discipline FROM tournaments ORDER BY id
    """)
    op.add_column("tournament_entries", sa.Column("tournament_discipline_id", sa.Integer(), nullable=True))
    op.execute("""
        UPDATE tournament_entries e
        SET tournament_discipline_id = td.id
        FROM tournament_disciplines td
        WHERE td.tournament_id = e.tournament_id
    """)
    op.alter_column("tournament_entries", "tournament_discipline_id", existing_type=sa.Integer(), nullable=False)
    op.create_foreign_key("fk_tournament_entries_tournament_discipline_id", "tournament_entries",
                          "tournament_disciplines", ["tournament_discipline_id"], ["id"])
    op.drop_constraint("uq_tournament_entries_knight", "tournament_entries", type_="unique")
    op.create_unique_constraint("uq_tournament_entries_discipline_knight", "tournament_entries",
                                ["tournament_discipline_id", "knight_id"])
    op.drop_constraint("fk_tournament_entries_tournament_id", "tournament_entries", type_="foreignkey")
    op.drop_column("tournament_entries", "tournament_id")

    op.drop_constraint("ck_tournaments_discipline", "tournaments", type_="check")
    op.drop_column("tournaments", "discipline")


def downgrade() -> None:
    op.add_column("tournaments", sa.Column("discipline", sa.String(length=20), nullable=True))
    op.execute("""
        UPDATE tournaments t
        SET discipline = (SELECT td.discipline FROM tournament_disciplines td
                          WHERE td.tournament_id = t.id ORDER BY td.id LIMIT 1)
    """)
    op.alter_column("tournaments", "discipline", existing_type=sa.String(length=20), nullable=False)
    op.create_check_constraint("ck_tournaments_discipline", "tournaments",
                               "discipline IN ('joust', 'melee', 'archery')")

    op.add_column("tournament_entries", sa.Column("tournament_id", sa.Integer(), nullable=True))
    op.execute("""
        UPDATE tournament_entries e
        SET tournament_id = td.tournament_id
        FROM tournament_disciplines td
        WHERE td.id = e.tournament_discipline_id
    """)
    op.execute("""
        DELETE FROM tournament_entries e
        USING tournament_entries e2
        WHERE e.tournament_id = e2.tournament_id AND e.knight_id = e2.knight_id AND e.id > e2.id
    """)
    op.alter_column("tournament_entries", "tournament_id", existing_type=sa.Integer(), nullable=False)
    op.create_foreign_key("fk_tournament_entries_tournament_id", "tournament_entries",
                          "tournaments", ["tournament_id"], ["id"])
    op.drop_constraint("uq_tournament_entries_discipline_knight", "tournament_entries", type_="unique")
    op.create_unique_constraint("uq_tournament_entries_knight", "tournament_entries", ["tournament_id", "knight_id"])
    op.drop_constraint("fk_tournament_entries_tournament_discipline_id", "tournament_entries", type_="foreignkey")
    op.drop_column("tournament_entries", "tournament_discipline_id")
    op.drop_table("tournament_disciplines")