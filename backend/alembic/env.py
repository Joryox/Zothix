from alembic import context
from sothix.core.db import engine
from sothix.models import Base

target_metadata = Base.metadata


def include_object(obj, name, type_, reflected, compare_to):
    """Alembic versiona solo las tablas del motor de IA; las de Django (auth_, django_, lab_) las versiona Django."""
    return not (type_ == "table" and reflected and compare_to is None
                and name.lower().startswith(("auth_", "django_", "lab_")))


def run_migrations_online() -> None:
    with engine().connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, include_object=include_object)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
