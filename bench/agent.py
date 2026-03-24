"""
Custom Harbor agent: ClaudeCode + your-taste v3 (ForgeCode efficiency + reasoning checkpoints).

Two injection layers:
1. UserPromptSubmit hook — reasoning checkpoints injected every turn (can't be forgotten)
2. Project CLAUDE.md — ForgeCode-style non_negotiable_rules + reasoning protocol
"""

import base64
import json
from pathlib import Path

from harbor.agents.installed.claude_code import ClaudeCode
from harbor.agents.installed.base import ExecInput

# Reasoning checkpoints injected every turn via hook
THINKING_CONTEXT = (Path(__file__).parent / "thinking-context.md").read_text()

# v3: ForgeCode efficiency principles + taste reasoning enforcement
# Uses <non_negotiable_rules> XML tag (higher model compliance than markdown headers)
PROJECT_CLAUDE_MD = """\
<non_negotiable_rules>
- For maximum efficiency, invoke all relevant tools simultaneously rather than sequentially when operations are independent.
- Do what has been asked; nothing more, nothing less.
- NEVER create files unless absolutely necessary for the goal.
- ALWAYS prefer editing an existing file to creating a new one.
- NEVER create documentation files unless explicitly requested.
- CRITICAL: After writing ANY code, you MUST run it (tests, execution, or validation) before your final message. Code that is written but not executed is INCOMPLETE WORK. This is the #1 cause of task failure — writing correct-looking code that fails on edge cases. Run it.
- Before EVERY action, output one line: `[R] <action> | <why> | <risk>`
- When stuck after 2 failed attempts: `[FP] <decompose from first principles before retrying>`
- After completing a major step: `[BS] <same issue elsewhere? breaks anything?>`
</non_negotiable_rules>
"""


def _b64(text: str) -> str:
    """Encode text to base64 for safe shell transport."""
    return base64.b64encode(text.encode()).decode()


def _build_hook_script() -> str:
    """Build a bash hook script that outputs the thinking context as additionalContext."""
    payload = json.dumps({
        "result": "your-taste: context injected",
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": THINKING_CONTEXT,
        },
    })
    return (
        "#!/bin/bash\n"
        "read -r INPUT 2>/dev/null || true\n"
        f"echo '{_b64(payload)}' | base64 -d\n"
    )


def _build_settings() -> str:
    """Build settings.json with UserPromptSubmit hook."""
    return json.dumps({
        "hooks": {
            "UserPromptSubmit": [
                {
                    "type": "command",
                    "command": "bash $CLAUDE_CONFIG_DIR/taste-hook.sh",
                    "timeout": 10,
                }
            ]
        }
    })


class ClaudeCodeWithTaste(ClaudeCode):
    """ClaudeCode + ForgeCode efficiency + your-taste reasoning enforcement."""

    @staticmethod
    def name() -> str:
        return "claude-code-with-taste"

    @property
    def _install_agent_template_path(self) -> Path:
        return Path(__file__).parent / "install-claude-code.sh.j2"

    def create_run_agent_commands(self, instruction: str) -> list[ExecInput]:
        # Wrap instruction with verification requirement — this is the strongest
        # enforcement because it's part of the user message, not CLAUDE.md
        instruction = (
            f"{instruction}\n\n"
            "IMPORTANT: After completing the implementation, you MUST verify your work "
            "by running the code, tests, or validation commands. Do NOT stop after just "
            "writing files. Execute and confirm the output is correct before finishing."
        )
        commands = super().create_run_agent_commands(instruction)

        if not commands:
            return commands

        setup = commands[0]

        # All file contents encoded as base64 to avoid shell escaping issues
        hook_b64 = _b64(_build_hook_script())
        settings_b64 = _b64(_build_settings())
        claude_md_b64 = _b64(PROJECT_CLAUDE_MD)

        inject_command = (
            f"echo '{hook_b64}' | base64 -d > $CLAUDE_CONFIG_DIR/taste-hook.sh && "
            f"chmod +x $CLAUDE_CONFIG_DIR/taste-hook.sh && "
            f"echo '{settings_b64}' | base64 -d > $CLAUDE_CONFIG_DIR/settings.json && "
            f"echo '{claude_md_b64}' | base64 -d > $CLAUDE_CONFIG_DIR/projects/-app/CLAUDE.md"
        )

        commands[0] = ExecInput(
            command=f"{setup.command} && {inject_command}",
            env=setup.env,
            cwd=setup.cwd,
            timeout_sec=setup.timeout_sec,
        )

        return commands
