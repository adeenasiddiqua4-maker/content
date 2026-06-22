"""
core/llm_client.py

Thin wrapper around the Anthropic API so every engine calls the LLM the
same way. Falls back to a deterministic mock response if no API key is
configured, so the pipeline runs end-to-end without network access.
"""

import os
from typing import Optional

try:
    import anthropic
except ImportError:
    anthropic = None


class LLMClient:
    def __init__(self, model: str = "claude-sonnet-4-6", mock: Optional[bool] = None):
        self.model = model
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        self.mock = mock if mock is not None else not bool(api_key)
        if not self.mock:
            self.client = anthropic.Anthropic(api_key=api_key)

    def complete(self, system: str, user: str, max_tokens: int = 1024) -> str:
        if self.mock:
            return self._mock_response(system, user)

        response = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(
            block.text for block in response.content if block.type == "text"
        )

    def _mock_response(self, system: str, user: str) -> str:
        """Deterministic stand-in so the pipeline is runnable with no API key."""
        return (
            "[MOCK LLM OUTPUT — set ANTHROPIC_API_KEY to get real generations]\n"
            f"(system context: {system[:60]}...)\n"
            f"(would respond to: {user[:120]}...)"
        )
