# AI Content Studio

Autonomous, three-engine content pipeline: Trend Radar → Daily Planner → Ghostwriter.
Runs all platforms simultaneously (X, LinkedIn, Reels, Carousel) on the daily
blueprint: 3x X, 2x LinkedIn, 2x Reels, 1x Carousel.

```
[Trend Radar Engine] --(verified trends, 97% conf.)--> [Daily Planner Engine]
                                                                |
                                                        (approval gate)
                                                                |
                                                                v
                                                      [Ghostwriter Engine]
                                                                |
                                              (platform-specific output, all
                                               platforms at once)
```

## What's actually built right now

Every engine described in the architecture is implemented and runnable
**today, with zero API keys**, in mock mode:

- **Trend Radar Engine** (`agents/trend_radar.py`) — pulls trends (mocked
  for now), runs each through the fact-checker, drops anything that doesn't
  clear the bar.
- **Fact-check filter** (`core/fact_checker.py`) — the actual logic behind
  "97% accurate." See the docstring at the top of that file for the math.
- **Daily Planner Engine** (`agents/daily_planner.py`) — relevance scoring,
  format allocation across all 4 platforms, angle calibration, and the
  human approval gate.
- **Ghostwriter Engine** (`agents/ghostwriter.py`) — voice-matched,
  platform-specific copy generation, with a hard list of banned AI-tell
  phrases.
- **Voice Vault** (`core/voice_vault.py`) — extracts a linguistic profile
  from 10-15 of your past posts.
- **Orchestrator** (`core/orchestrator.py`) — wires all three engines and
  the approval gate together.

## How the 97% accuracy bar works

Two gates, both must pass (full explanation in `core/fact_checker.py`):

1. **Floor gate** — at least 4 independent sources (was 3 at the 95% tier).
2. **Confidence gate** — sources are combined with a noisy-OR formula so
   confidence climbs toward 1.0 only when *multiple independent, credible*
   sources agree. A trend is approved only if confidence ≥ 0.97.

Tune `accuracy_threshold` and `min_corroborating_sources` in
`config/settings.yaml` if you ever want a different bar.

## Setup

```bash
cd ai-content-studio
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in keys when you're ready to go live
```

1. Open `config/settings.yaml` and replace `niche: "REPLACE_ME"` with your
   actual niche/content topic. This drives relevance scoring in the
   Daily Planner — it can't filter trends without it.
2. Drop 10-15 of your best past posts into `data/voice_samples/` (as plain
   text files) and call `VoiceVault.build_profile()` once to generate your
   style profile (a one-off script for this is the natural next addition —
   say the word and I'll add it).
3. Run the daily pipeline:

```bash
python scripts/run_daily.py
```

In mock mode this runs the **entire pipeline end-to-end** — trend
generation, fact-checking, planning, approval gate, and ghostwriting — with
simulated data, so you can see exactly how it behaves before connecting
anything live.

## Going from mock to live (next build step)

Each of these is a single stubbed function — no architecture changes
needed, just fill in the TODOs:

| What | Where | Suggested tool |
|---|---|---|
| Real trend data | `agents/trend_radar.py: fetch_raw_trends()` | Perplexity API or Exa.ai |
| Real LLM calls | already wired | `ANTHROPIC_API_KEY` in `.env` |
| Scheduling at 8:00 AM daily | `scripts/run_daily.py` | cron, or n8n/Make.com calling this script |
| Auto-publish after ghostwriting | `core/orchestrator.run_ghostwriter()` | n8n/Make.com webhook to each platform |

## Project layout

```
ai-content-studio/
├── agents/
│   ├── trend_radar.py       # Engine 1
│   ├── daily_planner.py     # Engine 2
│   └── ghostwriter.py       # Engine 3
├── core/
│   ├── fact_checker.py      # 97% verification logic
│   ├── llm_client.py        # Claude API wrapper (mock-aware)
│   ├── voice_vault.py       # style profile extraction
│   └── orchestrator.py      # wires everything together
├── templates/
│   └── platform_formats.py  # X / LinkedIn / Reels / Carousel format rules
├── config/
│   └── settings.yaml        # niche, thresholds, blueprint — EDIT THIS
├── scripts/
│   └── run_daily.py         # entry point
└── data/voice_samples/       # drop your past posts here
```
