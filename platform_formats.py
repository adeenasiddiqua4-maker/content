"""
templates/platform_formats.py

Format specs for every platform running simultaneously, per the daily
distribution blueprint (3x X, 2x LinkedIn, 2x Reels, 1x Carousel).
"""

PLATFORM_SPECS = {
    "twitter": {
        "label": "X Post",
        "instructions": (
            "Punchy, high-engagement hook in the first line. Use single-sentence "
            "line breaks. Conversational, built to spark replies. No hashtags. "
            "Max ~280 characters unless writing an explicit thread."
        ),
    },
    "linkedin": {
        "label": "LinkedIn Post",
        "instructions": (
            "Open with an intriguing hook that earns the 'See more' click. "
            "Whitespace-heavy — short lines, no dense paragraphs. Professional "
            "but bold point of view. Zero generic hashtags."
        ),
    },
    "reels": {
        "label": "Reels Script",
        "instructions": (
            "Structure: (1) a 3-second pattern-interrupting visual hook line, "
            "(2) rapid-fire value delivery in quick beats, (3) a highly specific, "
            "low-friction call to action. Write it as a beat-by-beat script, "
            "not prose."
        ),
    },
    "carousel": {
        "label": "Carousel Storyboard",
        "instructions": (
            "Slide 1: big bold question. Slides 2-4: one focused step/idea per "
            "slide. Slide 5: swipe-reward summary. Output as a numbered slide list."
        ),
    },
}

ANGLE_DESCRIPTIONS = {
    "contrarian_take": "Push back on the obvious consensus reaction to this trend.",
    "analytical_breakdown": "Break the trend down into its mechanics — the 'why' under the 'what'.",
    "beginners_framework": "Translate the trend into a simple framework a newcomer to the niche could use.",
}
