"""bandas por survey (Rubin)

Cada filtro pertenece a un survey: la «g» de ZTF y la «g» de Rubin son filtros distintos,
así que el nombre deja de ser único por sí solo y pasa a serlo junto con el survey.
"""
from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def _unica_de_nombre(conn) -> str | None:
    """Oracle nombró la restricción única original (SYS_C…); se busca por columna."""
    return conn.execute(sa.text(
        "select c.constraint_name from user_constraints c "
        "join user_cons_columns k on k.constraint_name = c.constraint_name "
        "where c.table_name = 'BAND' and c.constraint_type = 'U' and k.column_name = 'NAME' "
        "and (select count(*) from user_cons_columns k2 where k2.constraint_name = c.constraint_name) = 1"
    )).scalar()


def upgrade() -> None:
    conn = op.get_bind()
    nombre = _unica_de_nombre(conn)
    if nombre:
        op.drop_constraint(nombre, 'band', type_='unique')
    op.add_column('band', sa.Column('survey_id', sa.SmallInteger(), nullable=True))
    op.execute("update band set survey_id = 1")
    op.alter_column('band', 'survey_id', existing_type=sa.SmallInteger(), nullable=False)
    op.create_foreign_key('fk_band_survey', 'band', 'survey', ['survey_id'], ['id'])
    op.create_unique_constraint('uq_band_survey_name', 'band', ['survey_id', 'name'])


def downgrade() -> None:
    op.drop_constraint('uq_band_survey_name', 'band', type_='unique')
    op.drop_constraint('fk_band_survey', 'band', type_='foreignkey')
    op.drop_column('band', 'survey_id')
    op.create_unique_constraint(None, 'band', ['name'])
