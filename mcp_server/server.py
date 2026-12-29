"""The Tennis Journal MCP server: `python server.py` speaks MCP over stdio."""

from collections.abc import Sequence
from datetime import date
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from api_client import ApiMatch, Court, JournalApi, Opponent, Status, Tag
from config import load_settings

INSTRUCTIONS = """\
The tennis journal of one player: their matches, opponents and courts.
A match without a score is planned, one with a score is played."""

READ_ONLY = ToolAnnotations(read_only_hint=True)
ADDS_DATA = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False)


class Match(BaseModel):
    id: int
    match_date: date
    status: Status
    opponent: str
    court: str
    surface: str
    score: str | None
    notes: str | None
    tags: list[str]


class MatchList(BaseModel):
    total: int = Field(description="How many matches there are in all, also beyond the limit")
    matches: list[Match]


def create_server(api: JournalApi) -> MCPServer:
    server = MCPServer("tennis-journal", instructions=INSTRUCTIONS)

    @server.tool(title="List matches", annotations=READ_ONLY)
    async def list_matches(
        status: Annotated[
            Status | None,
            Field(description="Only planned or only played matches. Leave out for both."),
        ] = None,
        limit: Annotated[
            int, Field(ge=1, le=100, description="How many matches to return at most.")
        ] = 20,
    ) -> MatchList:
        """List the player's tennis matches, newest date first.

        Each match has its date, status, opponent, court, surface, score, tags and the
        player's own notes. Use it for questions about past results, upcoming matches or
        what the player wrote. If `total` is higher than the number of matches returned,
        call it again with a higher limit.
        """
        matches = [m for m in await api.list_matches() if status in (None, m.status)]
        return MatchList(total=len(matches), matches=[to_match(m) for m in matches[:limit]])

    @server.tool(title="List opponents", annotations=READ_ONLY)
    async def list_opponents() -> list[Opponent]:
        """List the opponents saved in the player's journal, sorted by name.

        Use it to see who the player can log a match against. For the matches
        themselves use list_matches.
        """
        return await api.list_opponents()

    @server.tool(title="List courts", annotations=READ_ONLY)
    async def list_courts() -> list[Court]:
        """List the tennis courts saved in the player's journal, with their surface.

        Use it to see where the player can log a match, or to find a court by its
        surface (clay, hard, grass or carpet).
        """
        return await api.list_courts()

    @server.tool(title="Add a match", annotations=ADDS_DATA)
    async def add_match(
        opponent: Annotated[
            str, Field(description="The full name of a saved opponent, in any letter case.")
        ],
        court: Annotated[
            str, Field(description="The full name of a saved court, in any letter case.")
        ],
        match_date: Annotated[
            date, Field(description="The day of the match as YYYY-MM-DD, past or future.")
        ],
        score: Annotated[
            str | None,
            Field(
                description="The player's score, one to five sets, for example 6-4 3-6 7-6(5). "
                "Leave out if the match has not been played yet."
            ),
        ] = None,
        notes: Annotated[
            str | None, Field(description="What the player wants to remember about the match.")
        ] = None,
        tags: Annotated[
            list[str], Field(description="Names of saved tags, for example league or windy.")
        ] = [],
    ) -> Match:
        """Log one new tennis match in the player's journal, planned or already played.

        The match is saved as played if it has a score, otherwise as planned. The
        opponent, court and tags must already exist in the journal; for an unknown name
        nothing is saved and the error lists the existing names. Never call it twice for
        the same match. It cannot change a match that is already saved.
        """
        body = {
            "opponent_id": id_of("opponent", opponent, await api.list_opponents()),
            "court_id": id_of("court", court, await api.list_courts()),
            "match_date": match_date.isoformat(),
            "score": score,
            "notes": notes,
            "tag_ids": [],
        }
        if tags:
            saved_tags = await api.list_tags()
            body["tag_ids"] = [id_of("tag", tag, saved_tags) for tag in tags]
        return to_match(await api.add_match(body))

    return server


def id_of(kind: str, name: str, rows: Sequence[Opponent | Court | Tag]) -> int:
    """The id of the row with this name. The API keeps names unique, ignoring letter case."""
    for row in rows:
        if row.name.lower() == name.strip().lower():
            return row.id
    existing = ", ".join(row.name for row in rows) or "none yet"
    raise ToolError(
        f'There is no {kind} "{name}" in the journal, so nothing was saved. '
        f"Saved {kind}s: {existing}. The player can add a new {kind} in the Tennis Journal app."
    )


def to_match(match: ApiMatch) -> Match:
    return Match(
        id=match.id,
        match_date=match.match_date,
        status=match.status,
        opponent=match.opponent.name,
        court=match.court.name,
        surface=match.court.surface,
        score=match.score,
        notes=match.notes,
        tags=[tag.name for tag in match.tags],
    )


if __name__ == "__main__":
    create_server(JournalApi(load_settings())).run()
