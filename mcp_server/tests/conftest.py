import pytest

from tests.fake_api import FakeApi


@pytest.fixture
def anyio_backend() -> str:
    """Async tests are marked with `pytest.mark.anyio`, from the anyio library of the SDK."""
    return "asyncio"


@pytest.fixture
def fake_api() -> FakeApi:
    return FakeApi()
