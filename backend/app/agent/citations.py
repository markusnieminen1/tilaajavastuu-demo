"""Builds the answer the UI shows. Sources and quotes come only from the API's citations."""

from app.documents.schemas import Answer, AnswerPart, AnswerSource


def source_of(number: int, chunk: dict, quote: str) -> AnswerSource:
    metadata = chunk["metadata"]
    section = [metadata.get("section"), metadata.get("subsection")]
    return AnswerSource(
        number=number,
        source=metadata["source"],
        section=" ".join(part for part in section if part) or None,
        title=metadata.get("title"),
        url=metadata.get("source_url"),
        quote=quote.strip(),
    )


def build_answer(question: str, blocks: list, found: list[dict]) -> Answer:
    sources: dict[tuple, AnswerSource] = {}
    parts = []
    for block in blocks:
        if block.type != "text":
            continue
        numbers = []
        for citation in block.citations or []:
            chunk = found[citation.search_result_index]
            # An unreadable page has only our own note, which must not pass for a quote
            if not chunk["content"]:
                continue
            key = (chunk["id"], citation.cited_text)
            if key not in sources:
                sources[key] = source_of(len(sources) + 1, chunk, citation.cited_text)
            if sources[key].number not in numbers:
                numbers.append(sources[key].number)
        parts.append(AnswerPart(text=block.text, sources=numbers))
    return Answer(question=question, parts=parts, sources=list(sources.values()))
