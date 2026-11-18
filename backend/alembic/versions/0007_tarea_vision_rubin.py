"""tarea vision_rubin en las particiones

La partición de entrenamiento, validación y prueba de Rubin se guarda como otra tarea.
"""
from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint('ck_task', 'dataset_split', type_='check')
    op.create_check_constraint('ck_task', 'dataset_split', "task IN ('vision','curvas','anomalias','vision_rubin')")


def downgrade() -> None:
    op.execute("delete from dataset_split where task = 'vision_rubin'")
    op.drop_constraint('ck_task', 'dataset_split', type_='check')
    op.create_check_constraint('ck_task', 'dataset_split', "task IN ('vision','curvas','anomalias')")
