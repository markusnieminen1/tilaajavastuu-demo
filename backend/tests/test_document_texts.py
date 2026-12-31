import uuid

from app.documents.texts import MAX_RUNS, DocumentTexts


def test_the_oldest_run_is_dropped():
    texts = DocumentTexts()
    runs = [uuid.uuid4() for _ in range(MAX_RUNS + 1)]

    for number, run_id in enumerate(runs):
        texts.add(run_id, {"ote.pdf": [str(number)]})

    assert MAX_RUNS == 50
    assert texts.get(runs[0]) is None
    assert texts.get(runs[1]) == {"ote.pdf": ["1"]}
    assert texts.get(runs[-1]) == {"ote.pdf": ["50"]}


def test_an_unknown_run_has_no_texts():
    assert DocumentTexts().get(uuid.uuid4()) is None
