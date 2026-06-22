"""
core/orchestrator.py

Wires the three engines together exactly as in the architecture diagram:

  [Trend Radar Engine] --(verified trends)--> [Daily Planner Engine]
                                                      |
                                              (approval gate)
                                                      |
                                                      v
                                            [Ghostwriter Engine]
                                                      |
                                        (platform-specific output, all
                                         platforms simultaneously)
"""

import os
import yaml
from dotenv import load_dotenv

from core.fact_checker import FactChecker
from core.llm_client import LLMClient
from core.voice_vault import VoiceVault
from agents.trend_radar import TrendRadarEngine
from agents.daily_planner import DailyPlannerEngine
from agents.ghostwriter import GhostwriterEngine


class ContentStudioPipeline:
    def __init__(self, config_path: str = "config/settings.yaml"):
        load_dotenv()
        with open(config_path) as f:
            self.config = yaml.safe_load(f)

        if self.config["niche"] == "REPLACE_ME":
            print(
                "[orchestrator] WARNING: niche is still set to 'REPLACE_ME' in "
                "config/settings.yaml. Relevance scoring will be meaningless until "
                "you set it."
            )

        use_mock = bool(self.config.get("use_mock_data", True)) or not os.environ.get("ANTHROPIC_API_KEY")

        self.llm = LLMClient(model=self.config["llm_model"], mock=use_mock)

        self.fact_checker = FactChecker(
            accuracy_threshold=self.config["accuracy_threshold"],
            min_corroborating_sources=self.config["min_corroborating_sources"],
            source_diversity_required=self.config["source_diversity_required"],
        )

        self.trend_radar = TrendRadarEngine(
            fact_checker=self.fact_checker,
            llm=self.llm,
            niche=self.config["niche"],
            use_mock=use_mock,
        )

        self.daily_planner = DailyPlannerEngine(
            llm=self.llm,
            niche=self.config["niche"],
            daily_blueprint=self.config["daily_blueprint"],
            angle_types=self.config["angle_types"],
        )

        self.voice_vault = VoiceVault(llm=self.llm, storage_path=f"{self.config['voice_vault_path']}/profile.json")
        self.ghostwriter = GhostwriterEngine(llm=self.llm, voice_vault=self.voice_vault)

    def run_until_dashboard(self):
        """Run engines 1 and 2, stop at the human approval gate."""
        print("[orchestrator] Running Trend Radar Engine...")
        verified_trends = self.trend_radar.run()
        print(f"[orchestrator] {len(verified_trends)} trend(s) cleared the {self.config['accuracy_threshold']*100:.0f}% bar.\n")

        print("[orchestrator] Running Daily Planner Engine...")
        dashboard = self.daily_planner.build_dashboard(verified_trends)
        print(dashboard.render())
        return dashboard

    def run_ghostwriter(self, dashboard):
        """Run engine 3 — only call this after the dashboard is approved."""
        print("[orchestrator] Running Ghostwriter Engine for all platforms simultaneously...")
        posts = self.ghostwriter.generate(dashboard)
        for post in posts:
            print(f"\n--- {post.platform.upper()} | angle: {post.angle} ---")
            print(post.content)
        return posts
