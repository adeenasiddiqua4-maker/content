"""
scripts/run_daily.py

Entry point: run this once a day (or schedule it via cron / n8n at the
schedule_time in config/settings.yaml) to generate the dashboard, pause for
approval, then generate final platform-specific posts.

Usage:
    python scripts/run_daily.py
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.orchestrator import ContentStudioPipeline


def main():
    pipeline = ContentStudioPipeline()
    dashboard = pipeline.run_until_dashboard()

    if not dashboard.slots:
        print("Nothing to approve today.")
        return

    answer = input("\nApprove this dashboard and generate final posts? [y/N]: ").strip().lower()
    if answer != "y":
        print("Stopped at approval gate. Re-run when ready.")
        return

    pipeline.daily_planner.approve(dashboard)
    pipeline.run_ghostwriter(dashboard)


if __name__ == "__main__":
    main()
