# Slack Integration

Fetches your recent Slack mentions, detects blockers, and surfaces Q3 roadmap decisions — all from the command line.

## Setup

### 1. Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps) and click **Create New App → From scratch**.
2. Under **OAuth & Permissions**, add these **Bot Token Scopes**:
   - `channels:history` — read messages in public channels
   - `channels:read` — list public channels
   - `groups:history` — read messages in private channels
   - `groups:read` — list private channels
   - `im:history` — read direct messages
   - `im:read` — list DM channels
   - `mpim:history` — read group DMs
   - `mpim:read` — list group DMs
   - `users:read` — resolve user IDs to names
3. Add this **User Token Scope** (needed for `search.messages`):
   - `search:read`
4. Click **Install to Workspace** and authorize the app.
5. Copy the **Bot User OAuth Token** (`xoxb-...`) and the **User OAuth Token** (`xoxp-...`).

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and paste your tokens
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Usage

### CLI

```bash
# Check mentions from the last 2 hours (default)
python -m integrations.slack.cli

# Custom time window + search query
python -m integrations.slack.cli --hours 4 --search "Q3 roadmap"
```

### Python API

```python
from integrations.slack import SlackClient, MentionsFetcher, MessageSearch, BlockerSummarizer

client = SlackClient()

# Fetch mentions from the last 2 hours
mentions = MentionsFetcher(client).fetch_recent(hours=2)

# Search for roadmap discussions
results = MessageSearch(client).search("Q3 roadmap", after_hours=2)

# Summarize blockers and roadmap items
summarizer = BlockerSummarizer()
blockers = summarizer.extract_blockers(mentions=mentions, search_results=results)
roadmap = summarizer.extract_roadmap_items(mentions=mentions, search_results=results)
print(summarizer.format_summary(blockers, roadmap))
```

## Architecture

```
integrations/slack/
├── __init__.py      # Public API exports
├── __main__.py      # python -m support
├── cli.py           # Command-line interface
├── client.py        # SlackClient — auth, rate-limit, Slack API wrapper
├── mentions.py      # MentionsFetcher — scans channels for @-mentions
├── search.py        # MessageSearch — keyword search via search.messages
├── summarizer.py    # BlockerSummarizer — classifies blockers & roadmap items
└── README.md
```

## Extending

- **Add new keyword categories** by editing `BLOCKER_KEYWORDS` or `ROADMAP_KEYWORDS` in `summarizer.py`.
- **Integrate with an LLM** for richer summarization by passing `BlockerItem` / `RoadmapItem` objects to your model.
- **Schedule as a cron job** or Slack slash-command for daily digests.
