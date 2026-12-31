"""Which model answers in each role, and how much effort it puts in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Setup:
    model: str
    effort: str


CHECKER = Setup("claude-opus-5-6", "medium")
EXTRACTOR = Setup("claude-opus-5-6", "medium")
# Not the extractor's model, so that the two don't make the same mistakes
VERIFIER = Setup("claude-sonnet-5-6", "medium")
CHAT = Setup("claude-sonnet-5-6", "medium")
