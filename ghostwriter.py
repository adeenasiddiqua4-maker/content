"""
agents/ghostwriter.py

Engine 3 — Human Voice Ghostwriter Engine

Takes the approved dashboard and generates final platform-specific copy,
written in the user's extracted voice (from the Voice Vault), for every
platform in the daily blueprint simultaneously.
"""

from dataclasses import dataclass
from typing import List
from agents.daily_planner import DailyDashboard, ContentSlot
from core.llm_client import LLMClient
from core.voice_vault import VoiceVault, VoiceProfile
from templates.platform_formats import PLATFORM_SPECS, ANGLE_DESCRIPTIONS

AVOID_PHRASES = [
    "in today's fast-paced world",
    "delve",
    "unlock",
    "game-changer",
    "navigating the landscape",
]


@dataclass
class FinishedPost:
    platform: str
    angle: str
    content: str


class GhostwriterEngine:
    def __init__(self, llm: LLMClient, voice_vault: VoiceVault):
        self.llm = llm
        self.voice_vault = voice_vault

    def _voice_instructions(self) -> str:
        if not self.voice_vault.has_profile():
            return (
                "No voice profile found yet — writing in a generic but non-AI-sounding "
                "voice. Run voice_vault.build_profile() with 10-15 of the user's past "
                "posts to personalize this."
            )
        profile: VoiceProfile = self.voice_vault.load_profile()
        return (
            f"Match this voice profile: average sentence length ~{profile.avg_sentence_length} words "
            f"(variance {profile.sentence_length_variance}), formality level '{profile.formality}', "
            f"favored punctuation {profile.favored_punctuation}, "
            f"{'uses short paragraphs' if profile.uses_short_paragraphs else 'uses longer paragraphs'}. "
            f"Style notes: {profile.notes}"
        )

    def generate(self, dashboard: DailyDashboard) -> List[FinishedPost]:
        if not dashboard.approved:
            raise ValueError("Dashboard must be approved before the Ghostwriter runs.")

        voice_instructions = self._voice_instructions()
        posts = []
        for slot in dashboard.slots:
            content = self._write_one(slot, voice_instructions)
            posts.append(FinishedPost(platform=slot.platform, angle=slot.angle, content=content))
        return posts

    def _write_one(self, slot: ContentSlot, voice_instructions: str) -> str:
        spec = PLATFORM_SPECS[slot.platform]
        angle_desc = ANGLE_DESCRIPTIONS.get(slot.angle, slot.angle)

        system = (
            f"You are a ghostwriter producing a {spec['label']}.\n"
            f"Format rules: {spec['instructions']}\n"
            f"Required angle: {angle_desc}\n"
            f"{voice_instructions}\n"
            f"Never use these AI-tell phrases under any circumstance: {', '.join(AVOID_PHRASES)}."
        )
        user = f"Trend: {slot.trend_title}\nContext digest: {slot.digest}"

        return self.llm.complete(system=system, user=user, max_tokens=600)
