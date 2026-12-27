"""Estimates the cost of a model call from list prices, in USD per million tokens.

Source: https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-28.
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
}


def cost_usd(call: ModelCall) -> float | None:
    # The API may answer with a dated id, such as claude-opus-5-6-20261001
    prices = PRICES.get(re.sub(r"-\d{8}$", "", call.model))
    if prices is None:
        return None
    return sum(getattr(call, kind) * price for kind, price in prices.items()) / 1_000_000
