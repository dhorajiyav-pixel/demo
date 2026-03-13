from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .client import SlackClient


@dataclass
class Mention:
    channel_id: str
    channel_name: str
    user_id: str
    user_name: str
    text: str
    ts: str
    permalink: str | None = None


class MentionsFetcher:
    """Scans accessible channels for messages that @-mention the authenticated
    bot user within a given time window."""

    def __init__(self, client: SlackClient) -> None:
        self.client = client

    def fetch_recent(self, hours: float = 2.0) -> list[Mention]:
        """Return messages mentioning the bot user from the last *hours* hours."""
        oldest = time.time() - hours * 3600
        user_id = self.client.authenticated_user_id
        mention_tag = f"<@{user_id}>"

        channels = self.client.get_channels()
        mentions: list[Mention] = []

        for channel in channels:
            ch_id = channel["id"]
            ch_name = channel.get("name", ch_id)

            try:
                messages = self.client.get_channel_history(ch_id, oldest=oldest)
            except Exception:
                continue

            for msg in messages:
                if mention_tag in msg.get("text", ""):
                    sender = msg.get("user", "unknown")
                    mentions.append(
                        Mention(
                            channel_id=ch_id,
                            channel_name=ch_name,
                            user_id=sender,
                            user_name=self.client.resolve_user_name(sender),
                            text=msg["text"],
                            ts=msg["ts"],
                        )
                    )

        mentions.sort(key=lambda m: float(m.ts), reverse=True)
        return mentions
