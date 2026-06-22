"""
core/fact_checker.py

Implements the verification filter that gates the Trend Radar Engine at a
97% accuracy threshold (raised from the 95% baseline).

How 97% is enforced (two independent gates, both must pass):

1. FLOOR GATE — min_corroborating_sources
   A trend needs at least N independently-published sources reporting it
   before it's even eligible. At 95% this was 3. At 97% it's 4.

2. CONFIDENCE GATE — noisy-OR combination
   Each source has a credibility weight in [0,1]. We treat each source as an
   independent piece of evidence and combine them with a noisy-OR:

       confidence = 1 - PRODUCT_over_sources(1 - weight_i)

   This has the property that confidence climbs toward 1.0 as more
   independent, credible sources agree, but a single low-credibility source
   can't push it over the line by itself. The trend is approved only if
   confidence >= accuracy_threshold (0.97).

   Example: 4 sources at weight 0.85 each ->
       confidence = 1 - (0.15)^4 = 1 - 0.000506 = 0.9995  (passes 0.97)
   But 4 sources at weight 0.5 each ->
       confidence = 1 - (0.5)^4 = 0.9375  (fails 0.97 — auto-rejected)

If source_diversity_required is set, duplicate sources from the same parent
outlet (e.g. two stories from the same wire service) only count once toward
the floor gate, since they aren't independent confirmation.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import math

# Known outlet credibility weights. Extend this as needed.
# Unknown domains fall back to DEFAULT_WEIGHT.
SOURCE_CREDIBILITY = {
    "reuters.com": 0.95,
    "apnews.com": 0.95,
    "bloomberg.com": 0.92,
    "nytimes.com": 0.9,
    "wsj.com": 0.9,
    "ft.com": 0.9,
    "bbc.com": 0.9,
    "theverge.com": 0.78,
    "techcrunch.com": 0.78,
    "axios.com": 0.8,
    "x.com": 0.55,          # raw social posts — low standalone weight
    "twitter.com": 0.55,
    "linkedin.com": 0.6,
    "reddit.com": 0.45,
}
DEFAULT_WEIGHT = 0.6

# Outlets that share a parent / wire feed — treated as ONE independent
# source for diversity purposes, not several.
PARENT_GROUPS = {
    "reuters.com": "reuters_group",
    "apnews.com": "ap_group",
}


@dataclass
class SourceMatch:
    domain: str
    url: str
    title: str
    published_recently: bool = True  # within ~24-48h


@dataclass
class VerificationResult:
    verified: bool
    confidence: float
    independent_source_count: int
    threshold: float
    min_sources_required: int
    reason: str
    sources: List[SourceMatch] = field(default_factory=list)


class FactChecker:
    def __init__(
        self,
        accuracy_threshold: float = 0.97,
        min_corroborating_sources: int = 4,
        source_diversity_required: bool = True,
    ):
        self.accuracy_threshold = accuracy_threshold
        self.min_corroborating_sources = min_corroborating_sources
        self.source_diversity_required = source_diversity_required

    def _weight(self, domain: str) -> float:
        return SOURCE_CREDIBILITY.get(domain.lower(), DEFAULT_WEIGHT)

    def _dedupe_by_parent(self, sources: List[SourceMatch]) -> List[SourceMatch]:
        if not self.source_diversity_required:
            return sources
        seen_groups = set()
        deduped = []
        for s in sources:
            group = PARENT_GROUPS.get(s.domain.lower(), s.domain.lower())
            if group in seen_groups:
                continue
            seen_groups.add(group)
            deduped.append(s)
        return deduped

    def _confidence(self, sources: List[SourceMatch]) -> float:
        """Noisy-OR combination of independent source credibility weights."""
        if not sources:
            return 0.0
        product_of_false = 1.0
        for s in sources:
            w = self._weight(s.domain)
            # Stale sources count for less — discount weight slightly.
            if not s.published_recently:
                w *= 0.8
            product_of_false *= (1 - w)
        return 1 - product_of_false

    def verify(self, trend_title: str, sources: List[SourceMatch]) -> VerificationResult:
        independent_sources = self._dedupe_by_parent(sources)
        n = len(independent_sources)
        confidence = round(self._confidence(independent_sources), 4)

        if n < self.min_corroborating_sources:
            return VerificationResult(
                verified=False,
                confidence=confidence,
                independent_source_count=n,
                threshold=self.accuracy_threshold,
                min_sources_required=self.min_corroborating_sources,
                reason=(
                    f"Only {n} independent source(s) found "
                    f"(need {self.min_corroborating_sources}) — auto-rejected."
                ),
                sources=independent_sources,
            )

        if confidence < self.accuracy_threshold:
            return VerificationResult(
                verified=False,
                confidence=confidence,
                independent_source_count=n,
                threshold=self.accuracy_threshold,
                min_sources_required=self.min_corroborating_sources,
                reason=(
                    f"Confidence {confidence} below {self.accuracy_threshold} "
                    f"threshold — auto-rejected."
                ),
                sources=independent_sources,
            )

        return VerificationResult(
            verified=True,
            confidence=confidence,
            independent_source_count=n,
            threshold=self.accuracy_threshold,
            min_sources_required=self.min_corroborating_sources,
            reason="Passed floor gate and confidence gate.",
            sources=independent_sources,
        )
