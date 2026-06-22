"""
agents/trend_radar.py

Engine 1 — Trend Radar Engine

Pulls trends from Google Trends / X / LinkedIn News / niche RSS, runs each
through the FactChecker for verification, and produces a short-form
analytical digest of only the trends that clear the 97% confidence bar.

Live data sources are stubbed behind fetch_raw_trends(). Plug in Perplexity
API / Exa.ai / Google Trends API / Twitter API there — see the TODOs.
Until you do, USE_MOCK_DATA returns realistic sample data so the rest of
the pipeline (Planner, Ghostwriter) is fully testable today.
"""

from dataclasses import dataclass, field
from typing import List
from core.fact_checker import FactChecker, SourceMatch, VerificationResult
from core.llm_client import LLMClient


@dataclass
class RawTrend:
    title: str
    raw_summary: str
    sources: List[SourceMatch] = field(default_factory=list)


@dataclass
class VerifiedTrend:
    title: str
    digest: str                 # what happened / why it matters / niche impact
    verification: VerificationResult


class TrendRadarEngine:
    def __init__(self, fact_checker: FactChecker, llm: LLMClient, niche: str, use_mock: bool = True):
        self.fact_checker = fact_checker
        self.llm = llm
        self.niche = niche
        self.use_mock = use_mock

    # ------------------------------------------------------------------
    # Data acquisition — replace the mock branch with real API calls.
    # ------------------------------------------------------------------
    def fetch_raw_trends(self) -> List[RawTrend]:
        if self.use_mock:
            return self._mock_trends()

        # TODO: wire up real sources, e.g.:
        #   - Perplexity API / Exa.ai for live web search + source URLs
        #   - Google Trends API (pytrends or official API)
        #   - Twitter/X API v2 recent search
        #   - LinkedIn News (no public API — typically scraped or via RSS proxy)
        #   - Niche-specific RSS feeds (feedparser)
        raise NotImplementedError(
            "Real trend sources not yet configured. Set use_mock=True, or "
            "implement the TODOs in fetch_raw_trends()."
        )

    def _mock_trends(self) -> List[RawTrend]:
        return [
            RawTrend(
                title="Major cloud provider announces pay-per-token pricing for agent workloads",
                raw_summary="A major cloud provider shifted agent-infrastructure pricing from per-seat to per-token.",
                sources=[
                    SourceMatch("reuters.com", "https://reuters.com/x1", "Cloud provider unveils new pricing"),
                    SourceMatch("bloomberg.com", "https://bloomberg.com/x1", "Pricing shift for AI agents"),
                    SourceMatch("techcrunch.com", "https://techcrunch.com/x1", "What the new pricing means"),
                    SourceMatch("theverge.com", "https://theverge.com/x1", "Agent pricing explained"),
                ],
            ),
            RawTrend(
                title="Unverified rumor about a product launch",
                raw_summary="A single account claims a launch is imminent.",
                sources=[
                    SourceMatch("x.com", "https://x.com/rumor1", "Insider claims launch soon"),
                ],
            ),
        ]

    # ------------------------------------------------------------------
    # Verification + digest generation
    # ------------------------------------------------------------------
    def run(self) -> List[VerifiedTrend]:
        raw_trends = self.fetch_raw_trends()
        verified_trends = []

        for trend in raw_trends:
            result = self.fact_checker.verify(trend.title, trend.sources)
            if not result.verified:
                print(f"[trend_radar] REJECTED: '{trend.title}' — {result.reason}")
                continue

            digest = self._build_digest(trend)
            verified_trends.append(VerifiedTrend(title=trend.title, digest=digest, verification=result))

        return verified_trends

    def _build_digest(self, trend: RawTrend) -> str:
        return self.llm.complete(
            system=(
                f"You are a sharp news analyst writing for an audience interested in: {self.niche}. "
                "Turn the trend into a tight, analytical bullet digest with exactly three bullets: "
                "what happened, why it matters right now, and how it specifically impacts this niche. "
                "No fluff, no generic AI phrasing."
            ),
            user=f"Trend: {trend.title}\nRaw summary: {trend.raw_summary}",
        )
