"""
core/voice_vault.py

Style & Vector Memory Vault: ingest 10-15 of the user's top-performing past
posts and extract a linguistic profile the Ghostwriter Engine uses to sound
like the user instead of like a generic AI.
"""

import json
import os
import statistics
from dataclasses import dataclass, asdict
from typing import List

from core.llm_client import LLMClient


@dataclass
class VoiceProfile:
    avg_sentence_length: float
    sentence_length_variance: float
    formality: str            # "casual" | "mixed" | "formal"
    favored_punctuation: List[str]
    uses_short_paragraphs: bool
    notes: str                # free-text LLM summary of quirks/tics to keep or avoid


class VoiceVault:
    def __init__(self, llm: LLMClient, storage_path: str = "data/voice_samples/profile.json"):
        self.llm = llm
        self.storage_path = storage_path

    def _sentence_lengths(self, text: str) -> List[int]:
        import re
        sentences = re.split(r"[.!?]+\s", text.strip())
        return [len(s.split()) for s in sentences if s.strip()]

    def build_profile(self, samples: List[str]) -> VoiceProfile:
        if not (10 <= len(samples) <= 15):
            print(
                f"[voice_vault] Warning: got {len(samples)} samples, "
                "recommended range is 10-15 for a stable profile."
            )

        all_lengths = []
        punctuation_counts = {"—": 0, "-": 0, ":": 0, ";": 0, "...": 0}
        for text in samples:
            all_lengths.extend(self._sentence_lengths(text))
            for p in punctuation_counts:
                punctuation_counts[p] += text.count(p)

        avg_len = statistics.mean(all_lengths) if all_lengths else 0
        variance = statistics.pvariance(all_lengths) if len(all_lengths) > 1 else 0
        favored = [p for p, c in punctuation_counts.items() if c > 0]
        favored.sort(key=lambda p: -punctuation_counts[p])

        formality = "casual" if avg_len < 14 else "formal" if avg_len > 22 else "mixed"
        short_paragraphs = avg_len < 16

        # LLM pass to capture qualitative tics a statistical pass will miss
        # (recurring phrases, humor style, rhetorical patterns).
        joined = "\n---\n".join(samples)
        notes = self.llm.complete(
            system=(
                "You are a writing-style analyst. Read these sample posts and summarize "
                "the author's recurring quirks, rhetorical tics, humor style, and anything "
                "they consistently avoid. Be concrete and specific. 3-5 sentences."
            ),
            user=joined,
        )

        profile = VoiceProfile(
            avg_sentence_length=round(avg_len, 1),
            sentence_length_variance=round(variance, 1),
            formality=formality,
            favored_punctuation=favored[:5],
            uses_short_paragraphs=short_paragraphs,
            notes=notes,
        )
        self._save(profile)
        return profile

    def _save(self, profile: VoiceProfile):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, "w") as f:
            json.dump(asdict(profile), f, indent=2)

    def load_profile(self) -> VoiceProfile:
        with open(self.storage_path) as f:
            return VoiceProfile(**json.load(f))

    def has_profile(self) -> bool:
        return os.path.exists(self.storage_path)
