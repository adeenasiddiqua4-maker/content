"""
agents/daily_planner.py

Engine 2 — Daily Planner Engine

Takes verified trends from the Trend Radar, scores them for niche relevance,
allocates them across the daily distribution blueprint (3x X, 2x LinkedIn,
2x Reels, 1x Carousel — all platforms simultaneously), assigns a viral
angle to each slot, and produces the dashboard that needs human approval
before the Ghostwriter runs.
"""

import itertools
from dataclasses import dataclass, field
from typing import List, Dict
from agents.trend_radar import VerifiedTrend
from core.llm_client import LLMClient


@dataclass
class ContentSlot:
    platform: str
    trend_title: str
    digest: str
    angle: str


@dataclass
class DailyDashboard:
    slots: List[ContentSlot] = field(default_factory=list)
    approved: bool = False

    def render(self) -> str:
        lines = ["=== DAILY CONTENT DASHBOARD (pending approval) ===\n"]
        for i, slot in enumerate(self.slots, 1):
            lines.append(f"{i}. [{slot.platform.upper()}] angle: {slot.angle}")
            lines.append(f"   Trend: {slot.trend_title}")
            lines.append(f"   Digest: {slot.digest[:200]}...")
            lines.append("")
        return "\n".join(lines)


class DailyPlannerEngine:
    def __init__(self, llm: LLMClient, niche: str, daily_blueprint: Dict[str, int], angle_types: List[str]):
        self.llm = llm
        self.niche = niche
        self.daily_blueprint = daily_blueprint
        self.angle_cycle = itertools.cycle(angle_types)

    # Step 1: Niche Filtering — relevance score per trend
    def score_relevance(self, trend: VerifiedTrend) -> float:
        response = self.llm.complete(
            system=(
                f"You score how relevant a trend is to this niche: {self.niche}. "
                "Respond with ONLY a number from 0 to 1 (e.g. 0.82)."
            ),
            user=f"Trend: {trend.title}\nDigest: {trend.digest}",
        )
        try:
            return float(response.strip().split()[0])
        except (ValueError, IndexError):
            return 0.5  # neutral fallback if the LLM didn't return a clean number

    # Step 2 + 3: Format Allocation + Angle Calibration
    def build_dashboard(self, verified_trends: List[VerifiedTrend]) -> DailyDashboard:
        scored = [(t, self.score_relevance(t)) for t in verified_trends]
        scored.sort(key=lambda pair: pair[1], reverse=True)
        ranked_trends = [t for t, _ in scored]

        if not ranked_trends:
            print("[daily_planner] No verified trends to plan with today.")
            return DailyDashboard(slots=[])

        slots: List[ContentSlot] = []
        trend_pool = itertools.cycle(ranked_trends)  # reuse top trends across platforms if needed

        for platform, count in self.daily_blueprint.items():
            for _ in range(count):
                trend = next(trend_pool)
                angle = next(self.angle_cycle)
                slots.append(
                    ContentSlot(
                        platform=platform,
                        trend_title=trend.title,
                        digest=trend.digest,
                        angle=angle,
                    )
                )

        return DailyDashboard(slots=slots)

    # Step 4: User Approval Gate
    def approve(self, dashboard: DailyDashboard) -> DailyDashboard:
        dashboard.approved = True
        return dashboard
