"""Puts the rule results and the values they were based on into what the UI shows."""

from datetime import date

from app.documents.display import LABELS, display_value
from app.documents.schemas import ExtractedValue, RejectedFile, RunResult, Upload
from app.rules.check import check_uploads, get_verdict
from app.rules.requirements import REQUIREMENTS


def extracted_values(uploads: list[Upload]) -> list[ExtractedValue]:
    requirement_names = {r.document_type: r.name for r in REQUIREMENTS}
    return [
        ExtractedValue(
            file=upload.file,
            field=LABELS[name],
            value=display_value(field.value),
            requirement=requirement_names[upload.certificate.document_type],
        )
        for upload in uploads
        if upload.certificate
        for name, field in upload.certificate
        if field.value is not None
    ]


def build_result(uploads: list[Upload], unread: list[RejectedFile], check_date: date) -> RunResult:
    checked = check_uploads(uploads, check_date)
    rejected = {file.file for file in checked.rejected_files}
    return RunResult(
        verdict=get_verdict(checked.requirements),
        requirements=checked.requirements,
        rejected_files=[*unread, *checked.rejected_files],
        extracted_values=extracted_values([u for u in uploads if u.file not in rejected]),
    )
