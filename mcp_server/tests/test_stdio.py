"""The real process, the way an MCP client starts it."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

CODE = Path(__file__).parents[1]


@pytest.fixture
def server_file(tmp_path: Path) -> Path:
    """A copy of the server without the developer's .env."""
    for file in CODE.glob("*.py"):
        shutil.copy(file, tmp_path)
    return tmp_path / "server.py"


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["auto", "legacy"])  # the new and the older MCP handshake
async def test_starts_from_another_folder_and_lists_its_tools(server_file, tmp_path, mode):
    shutil.copy(CODE / ".env.example", tmp_path / ".env")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    parameters = StdioServerParameters(
        command=sys.executable, args=[str(server_file)], cwd=elsewhere
    )

    async with Client(parameters, mode=mode) as client:
        assert len((await client.list_tools()).tools) == 4


def test_stops_without_settings(server_file: Path):
    environment = {name: value for name, value in os.environ.items() if name[:3] != "TJ_"}

    process = subprocess.run(
        [sys.executable, server_file],
        env=environment | {"TJ_PASSWORD": "top-secret-password"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert process.returncode == 1
    assert process.stdout == ""
    assert "TJ_API_URL" in process.stderr and "TJ_EMAIL" in process.stderr
    assert "top-secret-password" not in process.stderr
