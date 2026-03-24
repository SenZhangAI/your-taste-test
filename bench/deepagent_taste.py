"""
DeepAgents + your-taste Reasoning Checkpoints.

Inherits DeepAgentsWrapper and appends reasoning checkpoints to the system prompt.
This tests whether reasoning enforcement improves an already-competitive agent.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from deepagents_harbor.deepagents_wrapper import DeepAgentsWrapper

if TYPE_CHECKING:
    from deepagents_harbor.backend import HarborSandbox

# Load reasoning checkpoints from the same file used by your-taste hook
THINKING_CONTEXT = (Path(__file__).parent / "thinking-context.md").read_text()

REASONING_ENFORCEMENT = """

## REASONING PROTOCOL (MANDATORY)

You MUST follow this protocol on every task. It improves your accuracy.

### Before EVERY action (tool call / command)
State a brief `> Reasoning:` block:
1. What you are about to do
2. Why this approach (what alternatives you considered)
3. What assumption could be wrong

### After completing a subtask
State a `> Breadth-scan:` block:
1. Does the same issue exist elsewhere?
2. Does this change break anything adjacent?

### When stuck or uncertain
State a `> First-principles:` block — decompose to core constraints before trying another approach.

## REASONING CHECKPOINTS

""" + THINKING_CONTEXT


class DeepAgentWithTaste(DeepAgentsWrapper):
    """DeepAgents enhanced with your-taste reasoning enforcement."""

    @staticmethod
    def name() -> str:
        return "deepagent-with-taste"

    async def _get_formatted_system_prompt(self, backend: HarborSandbox) -> str:
        """Append reasoning checkpoints to the base system prompt."""
        base_prompt = await super()._get_formatted_system_prompt(backend)
        return base_prompt + REASONING_ENFORCEMENT
