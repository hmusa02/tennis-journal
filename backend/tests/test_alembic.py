from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect

import app.models  # noqa: F401  (registers the tables on Base.metadata)
from app.database import Base
from tests.conftest import APPLICATION_TABLES, alembic_config


def application_tables(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names()) & set(APPLICATION_TABLES)


def test_there_is_exactly_one_migration():
    revisions = list(ScriptDirectory.from_config(alembic_config()).walk_revisions())

    assert len(revisions) == 1


def test_downgrade_base_then_upgrade_head(test_engine: Engine):
    command.downgrade(alembic_config(), "base")
    assert application_tables(test_engine) == set()

    command.upgrade(alembic_config(), "head")
    assert application_tables(test_engine) == set(APPLICATION_TABLES)


def test_models_and_migration_agree(test_engine: Engine):
    with test_engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert differences == []
