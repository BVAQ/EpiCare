from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Deterministic constraint names make Alembic autogenerate diffs stable and
# let migrations drop/alter constraints by name across environments.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base for all ORM models. Table/column names are snake_case;
    model classes are PascalCase (e.g. `SeizureEvent` -> `seizure_event`)."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
