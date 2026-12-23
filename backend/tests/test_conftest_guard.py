import pytest

from tests.conftest import check_test_database_url

DEV_URL = "postgresql+psycopg://u:p@localhost:5433/tennis_journal"
TEST_URL = "postgresql+psycopg://u:p@localhost:5433/tennis_journal_test"


@pytest.mark.parametrize("test_url", [None, ""])
def test_guard_refuses_missing_test_database_url(test_url):
    with pytest.raises(ValueError, match="not set"):
        check_test_database_url(DEV_URL, test_url)


def test_guard_refuses_test_url_equal_to_database_url():
    with pytest.raises(ValueError, match="equals DATABASE_URL"):
        check_test_database_url(DEV_URL, DEV_URL)


def test_guard_accepts_a_separate_test_database():
    assert check_test_database_url(DEV_URL, TEST_URL) == TEST_URL
