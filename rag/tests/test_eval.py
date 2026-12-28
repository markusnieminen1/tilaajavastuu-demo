import json

import httpx2
import pytest

from evals.questions import QUESTIONS
from evals.retrieval import first_rank, hit_rate, main, mean_reciprocal_rank
from loader import tilaajavastuu


@pytest.mark.parametrize(
    "sections, rank",
    [(["7 §", "5 §"], 1), (["5 §", "7 §", "7 §"], 2), (["5 §"], None), ([], None)],
)
def test_first_rank(sections, rank):
    assert first_rank(sections, ["7 §", "8 §"]) == rank


def test_hit_rate_counts_ranks_up_to_the_limit():
    ranks = [1, 5, 6, None]

    assert hit_rate(ranks, 1) == 0.25
    assert hit_rate(ranks, 5) == 0.5


def test_mean_reciprocal_rank():
    assert mean_reciprocal_rank([1, 2, None, 4]) == 0.4375


def test_every_expected_section_is_loaded():
    loaded = {chunk["metadata"]["section"] for chunk in tilaajavastuu.chunks()}

    assert {section for _, expected in QUESTIONS for section in expected} <= loaded


def test_report_covers_both_search_types(capsys):
    def handle(request):
        body = json.loads(request.content)
        assert body["limit"] == 5
        assert body["filters"] == {"source": tilaajavastuu.SOURCE}
        section = "1 §" if request.url.path.endswith("semantic") else "99 §"
        return httpx2.Response(200, json={"results": [{"metadata": {"section": section}}]})

    main(httpx2.MockTransport(handle))

    output = capsys.readouterr().out
    hit = 1 / len(QUESTIONS)
    assert f"semantic: hit@1 {hit:.2f}, hit@5 {hit:.2f}, MRR {hit:.2f}" in output
    assert "keyword: hit@1 0.00, hit@5 0.00, MRR 0.00" in output
    assert f"missed: {QUESTIONS[0][0]} (expected 1 §)" in output


def test_failed_search_exits_with_the_reason():
    def handle(request):
        return httpx2.Response(503, json={"detail": "Embedding failed"})

    with pytest.raises(SystemExit, match="(?s)503.*Embedding failed"):
        main(httpx2.MockTransport(handle))
