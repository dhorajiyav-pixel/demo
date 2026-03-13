from __future__ import annotations

import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .client import SlackClient


@dataclass
class SearchResult:
    channel_name: str
    user_name: str
    text: str
    ts: str
    permalink: str


class MessageSearch:
    """High-level helpers for searching Slack messages by keyword or topic."""

    def __init__(self, client: SlackClient) -> None:
        self.client = client

    def search(
        self,
        query: str,
        after_hours: float | None = None,
    ) -> list[SearchResult]:
        """Search for messages matching *query*.

        If *after_hours* is given, the Slack search query is scoped to messages
        sent within that many hours from now (uses the ``after:`` modifier).
        """
        if after_hours is not None:
            from datetime import datetime, timedelta, timezone

            cutoff = datetime.now(timezone.utc) - timedelta(hours=after_hours)
            date_str = cutoff.strftime("%Y-%m-%d")
            query = f"{query} after:{date_str}"

        raw = self.client.search_messages(query)
        results: list[SearchResult] = []
        for match in raw:
            results.append(
                SearchResult(
                    channel_name=match.get("channel", {}).get("name", "unknown"),
                    user_name=match.get("username", "unknown"),
                    text=match.get("text", ""),
                    ts=match.get("ts", ""),
                    permalink=match.get("permalink", ""),
                )
            )
        return results
