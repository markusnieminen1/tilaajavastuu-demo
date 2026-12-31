import pytest

from app.agent.usage import summarize_usage
from app.documents.schemas import ModelCall
from app.llm.pricing import LONG_PROMPT, PRICES, cost_usd
from app.llm.setups import CHAT, CHECKER, EXTRACTOR, VERIFIER

MILLION = 1_000_000
OPUS, SONNET, HAIKU = "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"


def call(model=OPUS, input_tokens=0, output_tokens=0, **tokens):
    made = ModelCall(
        output={},
        model=model,
        prompt_version="test",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        **tokens,
    )
    made.cost_usd = cost_usd(made)
    return made


@pytest.mark.parametrize(
    ("kind", "opus", "sonnet"),
    [
        ("input_tokens", 4.00, 2.00),
        ("cache_write_5m_tokens", 5.00, 2.50),
        ("cache_write_1h_tokens", 8.00, 4.00),
        ("cache_read_tokens", 0.20, 0.10),
        ("output_tokens", 20.00, 10.00),
    ],
)
def test_a_million_tokens_cost_the_list_price(kind, opus, sonnet):
    assert call("claude-opus-5-6", **{kind: MILLION}).cost_usd == pytest.approx(opus)
    assert call("claude-sonnet-5-6", **{kind: MILLION}).cost_usd == pytest.approx(sonnet)


HAIKU_PRICES = {
    "input_tokens": (0.10, 0.50),
    "cache_write_5m_tokens": (0.125, 0.625),
    "cache_write_1h_tokens": (0.20, 1.00),
    "cache_read_tokens": (0.01, 0.05),
}


@pytest.mark.parametrize("kind", HAIKU_PRICES)
def test_a_long_prompt_has_a_higher_price_for_every_token(kind):
    short, long = HAIKU_PRICES[kind]

    at_limit = call(HAIKU, output_tokens=1000, **{kind: LONG_PROMPT})
    over = call(HAIKU, output_tokens=1000, **{kind: LONG_PROMPT + 1})

    assert at_limit.cost_usd == pytest.approx((100_000 * short + 1000 * 0.50) / MILLION)
    assert over.cost_usd == pytest.approx((100_001 * long + 1000 * 2.50) / MILLION)


def test_all_kinds_of_prompt_tokens_count_towards_a_long_prompt():
    quarter = {kind: LONG_PROMPT // 4 for kind in HAIKU_PRICES}
    shorts, longs = (sum(prices) for prices in zip(*HAIKU_PRICES.values()))

    assert call(HAIKU, **quarter).cost_usd == pytest.approx(25_000 * shorts / MILLION)
    over = call(HAIKU, **quarter | {"input_tokens": 25_001})
    assert over.cost_usd == pytest.approx((25_000 * longs + 0.50) / MILLION)


def test_the_answer_does_not_make_a_prompt_long():
    assert call(HAIKU, output_tokens=LONG_PROMPT + 1).cost_usd == pytest.approx(0.0500005)


def test_the_models_the_app_calls_have_a_price():
    assert {setup.model for setup in (CHECKER, EXTRACTOR, VERIFIER, CHAT)} <= set(PRICES)


def test_a_dated_model_id_has_the_price_of_its_model():
    assert call(f"{OPUS}-20261001", output_tokens=MILLION).cost_usd == pytest.approx(20)


@pytest.mark.parametrize("model", ["claude-opus-5", "claude-opus-5-6-fast", "fixed"])
def test_a_similar_name_is_not_a_known_price(model):
    assert call(model, output_tokens=MILLION).cost_usd is None


def test_calls_are_added_up_by_model_and_in_total():
    usage = summarize_usage(
        [
            call(OPUS, 100, 10, cache_read_tokens=1, cache_write_5m_tokens=2),
            call(OPUS, 200, 20, cache_write_1h_tokens=3),
            call(SONNET, 1000, 100),
        ]
    )

    opus, sonnet = usage.models
    assert (opus.model, opus.calls, opus.input_tokens, opus.output_tokens) == (OPUS, 2, 306, 30)
    assert opus.cost_usd == pytest.approx((300 * 4 + 0.2 + 2 * 5 + 3 * 8 + 30 * 20) / MILLION)
    assert (sonnet.model, sonnet.calls) == (SONNET, 1)
    total = usage.total
    assert (total.calls, total.input_tokens, total.output_tokens) == (3, 1306, 130)
    assert total.cost_usd == pytest.approx(opus.cost_usd + sonnet.cost_usd)


def test_an_unknown_price_makes_the_sums_unknown():
    usage = summarize_usage([call(OPUS, 100), call("claude-next", 100)])

    costs = {model.model: model.cost_usd for model in usage.models}
    assert costs["claude-next"] is None and costs[OPUS] > 0
    assert usage.total.cost_usd is None
    assert usage.total.input_tokens == 200
