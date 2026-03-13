from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .mentions import Mention
    from .search import SearchResult

BLOCKER_KEYWORDS = [
    "blocked",
    "blocker",
    "blocking",
    "stuck",
    "waiting on",
    "waiting for",
    "depends on",
    "dependency",
    "can't proceed",
    "cannot proceed",
    "need approval",
    "needs approval",
    "urgent",
    "help needed",
]

ROADMAP_KEYWORDS = [
    "roadmap",
    "q3",
    "q3 roadmap",
    "decision",
    "prioriti",
    "timeline",
    "planning",
    "milestones",
]

_BLOCKER_PATTERN = re.compile(
    "|".join(re.escape(kw) for kw in BLOCKER_KEYWORDS), re.IGNORECASE
)
_ROADMAP_PATTERN = re.compile(
    "|".join(re.escape(kw) for kw in ROADMAP_KEYWORDS), re.IGNORECASE
)


@dataclass
class BlockerItem:
    source: str
    user_name: str
    text: str
    matched_keywords: list[str] = field(default_factory=list)


@dataclass
class RoadmapItem:
    source: str
    user_name: str
    text: str
    waiting_for_decision: bool = False
    matched_keywords: list[str] = field(default_factory=list)


class BlockerSummarizer:
    """Classifies a list of mentions / search results into blockers and
    roadmap-related items, producing a human-readable summary."""

    def extract_blockers(
        self,
        mentions: list[Mention] | None = None,
        search_results: list[SearchResult] | None = None,
    ) -> list[BlockerItem]:
        items: list[BlockerItem] = []
        for m in mentions or []:
            kws = _BLOCKER_PATTERN.findall(m.text)
            if kws:
                items.append(
                    BlockerItem(
                        source=f"#{m.channel_name}",
                        user_name=m.user_name,
                        text=m.text,
                        matched_keywords=list({k.lower() for k in kws}),
                    )
                )
        for sr in search_results or []:
            kws = _BLOCKER_PATTERN.findall(sr.text)
            if kws:
                items.append(
                    BlockerItem(
                        source=f"#{sr.channel_name}",
                        user_name=sr.user_name,
                        text=sr.text,
                        matched_keywords=list({k.lower() for k in kws}),
                    )
                )
        return items

    def extract_roadmap_items(
        self,
        mentions: list[Mention] | None = None,
        search_results: list[SearchResult] | None = None,
    ) -> list[RoadmapItem]:
        items: list[RoadmapItem] = []
        for m in mentions or []:
            kws = _ROADMAP_PATTERN.findall(m.text)
            if kws:
                waiting = self._looks_like_decision_request(m.text)
                items.append(
                    RoadmapItem(
                        source=f"#{m.channel_name}",
                        user_name=m.user_name,
                        text=m.text,
                        waiting_for_decision=waiting,
                        matched_keywords=list({k.lower() for k in kws}),
                    )
                )
        for sr in search_results or []:
            kws = _ROADMAP_PATTERN.findall(sr.text)
            if kws:
                waiting = self._looks_like_decision_request(sr.text)
                items.append(
                    RoadmapItem(
                        source=f"#{sr.channel_name}",
                        user_name=sr.user_name,
                        text=sr.text,
                        waiting_for_decision=waiting,
                        matched_keywords=list({k.lower() for k in kws}),
                    )
                )
        return items

    @staticmethod
    def format_summary(
        blockers: list[BlockerItem],
        roadmap_items: list[RoadmapItem],
    ) -> str:
        lines: list[str] = []

        lines.append("=" * 60)
        lines.append("SLACK SUMMARY")
        lines.append("=" * 60)

        lines.append("")
        lines.append(f"BLOCKERS ({len(blockers)} found)")
        lines.append("-" * 40)
        if blockers:
            for i, b in enumerate(blockers, 1):
                lines.append(f"  {i}. [{b.source}] {b.user_name}: {b.text[:200]}")
                lines.append(f"     Keywords: {', '.join(b.matched_keywords)}")
        else:
            lines.append("  No blockers detected.")

        lines.append("")
        decision_items = [r for r in roadmap_items if r.waiting_for_decision]
        lines.append(f"Q3 ROADMAP ({len(roadmap_items)} mentions, "
                      f"{len(decision_items)} awaiting decision)")
        lines.append("-" * 40)
        if roadmap_items:
            for i, r in enumerate(roadmap_items, 1):
                decision_flag = " [DECISION NEEDED]" if r.waiting_for_decision else ""
                lines.append(
                    f"  {i}. [{r.source}] {r.user_name}{decision_flag}: "
                    f"{r.text[:200]}"
                )
        else:
            lines.append("  No Q3 roadmap mentions found.")

        lines.append("")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def _looks_like_decision_request(text: str) -> bool:
        decision_phrases = [
            "waiting for a decision",
            "waiting on a decision",
            "need a decision",
            "needs a decision",
            "decision needed",
            "pending decision",
            "need your input",
            "waiting for your",
            "what do you think",
            "can you decide",
            "please decide",
            "approve",
            "sign off",
            "sign-off",
            "go ahead",
            "green light",
        ]
        lower = text.lower()
        return any(phrase in lower for phrase in decision_phrases)
