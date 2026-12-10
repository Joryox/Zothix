"""quita la tabla chat_turn (la pantalla «Pregúntale» ya no existe)"""
import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_chat_conversation", table_name="chat_turn")
    op.drop_table("chat_turn")


def downgrade() -> None:  # vuelve a crear la tabla vacía, como la dejó la migración 0005
    op.create_table("chat_turn",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("conversation_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("question", sa.String(length=1000), nullable=False),
        sa.Column("intent", sa.String(length=30), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("sources", sa.JSON(), nullable=False),
        sa.Column("trace", sa.JSON(), nullable=False),
        sa.Column("mentioned_oid", sa.String(length=20), nullable=True),
        sa.PrimaryKeyConstraint("id"))
    op.create_index("ix_chat_conversation", "chat_turn", ["conversation_id", "id"], unique=False)
