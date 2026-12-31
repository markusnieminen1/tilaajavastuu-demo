"""Estimates the cost of a model call from list prices, in USD per million tokens.

Source: https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-28,
and for Haiku 5.5 https://platform.claude.com/docs/en/models/haiku-5-5/overview, read 2026-12-31.
Standard speed, global routing and no batch discount, which is how the app calls the API.
"""

import re

from app.documents.schemas import ModelCall

PRICES = {
    "claude-opus-5-6": {
        "input_tokens": 4.00,
        "cache_write_5m_tokens": 5.00,
        "cache_write_1h_tokens": 8.00,
        "cache_read_tokens": 0.20,
        "output_tokens": 20.00,
    },
    "claude-sonnet-5-6": {
        "input_tokens": 2.00,
        "cache_write_5m_tokens": 2.50,
        "cache_write_1h_tokens": 4.00,
        "cache_read_tokens": 0.10,
        "output_tokens": 10.00,
    },
    "claude-haiku-5-5": {
        "input_tokens": 0.10,
        "cache_write_5m_tokens": 0.125,
        "cache_write_1h_tokens": 0.20,
        "cache_read_tokens": 0.01,
        "output_tokens": 0.50,
    },
}
# A prompt longer than this has the long price for all of its tokens, the answer included
LONG_PROMPT = 100_000
LONG_PROMPT_PRICES = {
    "claude-haiku-5-5": {
        "input_tokens": 0.50,
        "cache_write_5m_tokens": 0.625,
        "cache_write_1h_tokens": 1.00,
        "cache_read_tokens": 0.05,
        "output_tokens": 2.50,
    },
}


def prompt_tokens(call: ModelCall) -> int:
    return (
        call.input_tokens
        + call.cache_write_5m_tokens
        + call.cache_write_1h_tokens
        + call.cache_read_tokens
    )


def prices_of(call: ModelCall) -> dict[str, float] | None:
    # The API may answer with a dated id, such as claude-opus-5-6-20261001
    model = re.sub(r"-\d{8}$", "", call.model)
    if prompt_tokens(call) > LONG_PROMPT and model in LONG_PROMPT_PRICES:
        return LONG_PROMPT_PRICES[model]
    return PRICES.get(model)


def cost_usd(call: ModelCall) -> float | None:
    prices = prices_of(call)
    if prices is None:
        return None
    return sum(getattr(call, kind) * price for kind, price in prices.items()) / 1_000_000
