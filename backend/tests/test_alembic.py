from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, inspect, text

import app.models  # noqa: F401  (registers the tables on Base.metadata)
from app.database import Base
from tests.conftest import APPLICATION_TABLES, alembic_config


def application_tables(engine: Engine) -> set[str]:
    return set(inspect(engine).get_table_names()) & set(APPLICATION_TABLES)


def test_the_migrations_are_one_line():
    script = ScriptDirectory.from_config(alembic_config())

    assert len(script.get_bases()) == 1
    assert len(script.get_heads()) == 1


def test_downgrade_base_then_upgrade_head(test_engine: Engine):
    command.downgrade(alembic_config(), "base")
    assert application_tables(test_engine) == set()

    command.upgrade(alembic_config(), "head")
    assert application_tables(test_engine) == set(APPLICATION_TABLES)


def test_the_question_count_migration_keeps_existing_users(test_engine: Engine):
    before_question_count = "7fe09c88a465"
    command.downgrade(alembic_config(), before_question_count)
    with test_engine.begin() as connection:
        connection.execute(text("INSERT INTO users (email, password_hash) VALUES ('a@b.c', 'h')"))

    command.upgrade(alembic_config(), "head")
    with test_engine.connect() as connection:
        row = connection.execute(text("SELECT email, ask_date, ask_count FROM users")).one()
    assert row == ("a@b.c", None, 0)

    command.downgrade(alembic_config(), before_question_count)
    with test_engine.connect() as connection:
        assert connection.scalar(text("SELECT email FROM users")) == "a@b.c"

    command.upgrade(alembic_config(), "head")


def test_models_and_migration_agree(test_engine: Engine):
    with test_engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert differences == []
