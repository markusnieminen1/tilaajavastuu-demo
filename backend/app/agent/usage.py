"""Adds up what the model calls of a run used."""

from app.documents.schemas import ModelCall, ModelUsage, TokenUsage, UsageSummary
from app.llm.pricing import prompt_tokens


def add_up(calls: list[ModelCall]) -> TokenUsage:
    costs = [call.cost_usd for call in calls]
    return TokenUsage(
        calls=len(calls),
        input_tokens=sum(prompt_tokens(call) for call in calls),
        output_tokens=sum(call.output_tokens for call in calls),
        # One unknown price makes the sum unknown, never smaller
        cost_usd=None if None in costs else sum(costs),
    )


def summarize_usage(calls: list[ModelCall]) -> UsageSummary:
    models = sorted({call.model for call in calls})
    return UsageSummary(
        models=[
            ModelUsage(model=model, **dict(add_up([c for c in calls if c.model == model])))
            for model in models
        ],
        total=add_up(calls),
    )
