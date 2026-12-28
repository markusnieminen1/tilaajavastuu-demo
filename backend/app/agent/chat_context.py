"""What the model is told about a run: results and values, never the text of a document."""

import json

EARLIER_QUESTIONS = 3


def context_text(result: dict, earlier: list[dict]) -> str:
    data = {
        "verdict": result["verdict"],
        "requirements": [
            {key: requirement.get(key) for key in ("name", "status", "reason", "section", "checks")}
            for requirement in result["requirements"]
        ],
        "extractedValues": [
            {key: value[key] for key in ("requirement", "field", "value")}
            for value in result["extractedValues"]
        ],
        # Runs saved by an earlier version have no warnings and no checks
        "warnings": result.get("warnings", []),
        "earlierQuestions": [
            {
                "question": answer["question"],
                "answer": "".join(part["text"] for part in answer["parts"]),
            }
            for answer in earlier[-EARLIER_QUESTIONS:]
        ],
    }
    # A value can't close the tag around the data
    encoded = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f"<tarkistus>\n{encoded}\n</tarkistus>"
