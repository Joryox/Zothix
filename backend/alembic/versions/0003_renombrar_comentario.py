"""Renombra human_review.comment a note («comment» es palabra reservada en Oracle)."""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('ALTER TABLE human_review RENAME COLUMN "comment" TO note')


def downgrade() -> None:
    op.execute('ALTER TABLE human_review RENAME COLUMN note TO "comment"')
