"""Which model answers in each role, and how much effort it puts in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Setup:
    model: str
    effort: str


# Chosen with evals/benchmark.py, see evals/RESULTS.md
CHECKER = Setup("claude-haiku-5-5", "low")
EXTRACTOR = Setup("claude-haiku-5-5", "medium")
# Not the extractor's model, so that the two don't make the same mistakes
VERIFIER = Setup("claude-sonnet-5-6", "low")
CHAT = Setup("claude-sonnet-5-6", "low")
