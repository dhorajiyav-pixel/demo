#!/usr/bin/env python3
"""CLI entry-point for the Slack integration.

Usage:
    python -m integrations.slack.cli --hours 2
    python -m integrations.slack.cli --hours 4 --search "Q3 roadmap"
"""

from __future__ import annotations

import argparse
import sys

from .client import SlackClient
from .mentions import MentionsFetcher
from .search import MessageSearch
from .summarizer import BlockerSummarizer


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Fetch Slack mentions, detect blockers, and surface Q3 roadmap decisions."
    )
    parser.add_argument(
        "--hours",
        type=float,
        default=2.0,
        help="Look-back window in hours (default: 2)",
    )
    parser.add_argument(
        "--search",
        type=str,
        default=None,
        help="Additional search query to run (e.g. 'Q3 roadmap')",
    )
    parser.add_argument(
        "--bot-token",
        type=str,
        default=None,
        help="Slack bot token (overrides SLACK_BOT_TOKEN env var)",
    )
    parser.add_argument(
        "--user-token",
        type=str,
        default=None,
        help="Slack user token (overrides SLACK_USER_TOKEN env var)",
    )
    args = parser.parse_args(argv)

    try:
        client = SlackClient(
            bot_token=args.bot_token,
            user_token=args.user_token,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Fetching mentions from the last {args.hours} hour(s)...")
    fetcher = MentionsFetcher(client)
    mentions = fetcher.fetch_recent(hours=args.hours)
    print(f"  Found {len(mentions)} mention(s).")

    search_results = []
    searcher = MessageSearch(client)
    if args.search and client.user_client:
        print(f'Searching for "{args.search}"...')
        search_results = searcher.search(args.search, after_hours=args.hours)
        print(f"  Found {len(search_results)} result(s).")

    if not args.search:
        print('Searching for "Q3 roadmap" by default...')
        if client.user_client:
            search_results = searcher.search("Q3 roadmap", after_hours=args.hours)
            print(f"  Found {len(search_results)} result(s).")
        else:
            print("  Skipped (no user token for search API).")

    summarizer = BlockerSummarizer()
    blockers = summarizer.extract_blockers(mentions=mentions, search_results=search_results)
    roadmap = summarizer.extract_roadmap_items(mentions=mentions, search_results=search_results)

    print()
    print(summarizer.format_summary(blockers, roadmap))


if __name__ == "__main__":
    main()
