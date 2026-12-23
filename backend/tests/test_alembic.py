from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

from app.config import settings

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def alembic_config() -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", settings.test_database_url.replace("%", "%%"))
    return config


def test_upgrade_head_runs_on_the_test_database(test_engine: Engine):
    command.upgrade(alembic_config(), "head")

    assert inspect(test_engine).has_table("alembic_version")
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM alembic_version")).scalar() == 0


def test_downgrade_base_runs_on_the_test_database():
    command.downgrade(alembic_config(), "base")
