from __future__ import annotations

import os
import time
from typing import Any

from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

load_dotenv()


class SlackClient:
    """Thin wrapper around the Slack WebClient that handles auth, rate-limits,
    and provides convenience helpers used by the rest of the integration."""

    def __init__(
        self,
        bot_token: str | None = None,
        user_token: str | None = None,
    ) -> None:
        self.bot_token = bot_token or os.getenv("SLACK_BOT_TOKEN")
        self.user_token = user_token or os.getenv("SLACK_USER_TOKEN")

        if not self.bot_token:
            raise ValueError(
                "SLACK_BOT_TOKEN is required. Set it in .env or pass it explicitly."
            )

        self.bot_client = WebClient(token=self.bot_token)
        self.user_client = (
            WebClient(token=self.user_token) if self.user_token else None
        )
        self._user_id: str | None = None
        self._user_cache: dict[str, str] = {}

    @property
    def authenticated_user_id(self) -> str:
        if self._user_id is None:
            resp = self._call(self.bot_client.auth_test)
            self._user_id = resp["user_id"]
        return self._user_id

    def resolve_user_name(self, user_id: str) -> str:
        if user_id not in self._user_cache:
            try:
                resp = self._call(self.bot_client.users_info, user=user_id)
                profile = resp["user"]["profile"]
                self._user_cache[user_id] = (
                    profile.get("display_name")
                    or profile.get("real_name")
                    or user_id
                )
            except SlackApiError:
                self._user_cache[user_id] = user_id
        return self._user_cache[user_id]

    def get_channels(self, types: str = "public_channel,private_channel") -> list[dict]:
        channels: list[dict] = []
        cursor = None
        while True:
            resp = self._call(
                self.bot_client.conversations_list,
                types=types,
                limit=200,
                cursor=cursor,
            )
            channels.extend(resp.get("channels", []))
            cursor = resp.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break
        return channels

    def get_channel_history(
        self,
        channel_id: str,
        oldest: float | None = None,
        latest: float | None = None,
        limit: int = 200,
    ) -> list[dict]:
        messages: list[dict] = []
        cursor = None
        while True:
            kwargs: dict[str, Any] = {
                "channel": channel_id,
                "limit": limit,
                "cursor": cursor,
            }
            if oldest is not None:
                kwargs["oldest"] = str(oldest)
            if latest is not None:
                kwargs["latest"] = str(latest)

            resp = self._call(self.bot_client.conversations_history, **kwargs)
            messages.extend(resp.get("messages", []))
            cursor = resp.get("response_metadata", {}).get("next_cursor")
            if not cursor:
                break
        return messages

    def search_messages(self, query: str, sort: str = "timestamp", count: int = 50) -> list[dict]:
        """Search messages using the Slack search API (requires a user token)."""
        if not self.user_client:
            raise ValueError(
                "SLACK_USER_TOKEN is required for search. "
                "Set it in .env or pass it to SlackClient."
            )
        resp = self._call(
            self.user_client.search_messages,
            query=query,
            sort=sort,
            count=count,
        )
        return resp.get("messages", {}).get("matches", [])

    @staticmethod
    def _call(method, **kwargs) -> dict:
        """Call a Slack API method with basic retry on rate-limit (HTTP 429)."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                return method(**kwargs).data
            except SlackApiError as exc:
                if exc.response.status_code == 429 and attempt < max_retries - 1:
                    retry_after = int(exc.response.headers.get("Retry-After", 1))
                    time.sleep(retry_after)
                    continue
                raise
