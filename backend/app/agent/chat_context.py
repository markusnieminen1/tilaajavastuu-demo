"""What the model is told about a run: results, values and file names, never the text of a document."""

import json

EARLIER_QUESTIONS = 3
# The words the page shows, so that an answer does not quote the internal ones
STATUSES = {
    "passed": "Kunnossa",
    "failed": "Ei kunnossa",
    "unclear": "Tarkista käsin",
    "not_checked": "Ei tarkistettu",
}
VERDICTS = STATUSES | {"incomplete": "Puutteita", "not_checked": "Mitään ei tarkistettu"}


def in_words(requirement: dict) -> dict:
    told = {key: requirement.get(key) for key in ("name", "status", "reason", "section", "checks")}
    told["status"] = STATUSES.get(told["status"], told["status"])
    told["checks"] = [
        check | {"status": STATUSES.get(check["status"], check["status"])}
        for check in told["checks"] or []
    ]
    return told


def context_text(result: dict, files: list[str], earlier: list[dict]) -> str:
    data = {
        "verdict": VERDICTS.get(result["verdict"], result["verdict"]),
        "files": files,
        "requirements": [in_words(requirement) for requirement in result["requirements"]],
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
