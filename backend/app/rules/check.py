from datetime import date

from app.documents.schemas import (
    CheckResult,
    DocumentType,
    RejectedFile,
    RequirementResult,
    Status,
    Upload,
    Verdict,
)
from app.rules.common import judge_certificate, read
from app.rules.legitimacy import Legitimacy, judge_file
from app.rules.requirements import REQUIREMENTS, Requirement

# Worst first
STATUS_ORDER = [Status.FAILED, Status.UNCLEAR, Status.PASSED]


def claimed_types(upload: Upload) -> set[DocumentType]:
    certificate_type = upload.certificate.document_type if upload.certificate else None
    return {upload.check.document_type.value, certificate_type}


def can_be_judged(upload: Upload) -> bool:
    return any(requirement.document_type in claimed_types(upload) for requirement in REQUIREMENTS)


def newest(uploads: list[Upload]) -> list[Upload]:
    """All of them when a date is unreadable, as any could be the newest."""
    dates = [read(upload.certificate.issued_on) for upload in uploads]
    if None in dates:
        return uploads
    return [upload for upload, issued in zip(uploads, dates) if issued == max(dates)]


def judge_accepted(
    requirement: Requirement, uploads: list[Upload], check_date: date
) -> tuple[Status, str, str | None]:
    if not uploads:
        return Status.MISSING, "Hyväksyttävää todistusta ei löytynyt tiedostoista.", None
    judged = [
        (*judge_certificate(upload.certificate, check_date, requirement.judge), upload.file)
        for upload in newest(uploads)
    ]
    return min(judged, key=lambda result: STATUS_ORDER.index(result[0]))


def check_requirement(
    requirement: Requirement,
    accepted: list[Upload],
    doubtful: list[tuple[Upload, str]],
    check_date: date,
) -> RequirementResult:
    of_type = [u for u in accepted if u.certificate.document_type == requirement.document_type]
    status, reason, file = judge_accepted(requirement, of_type, check_date)
    doubts = [(u, why) for u, why in doubtful if requirement.document_type in claimed_types(u)]
    if doubts and status != Status.FAILED:
        upload, reason = doubts[0]
        status, file = Status.UNCLEAR, upload.file
    return RequirementResult(
        name=requirement.name,
        status=status,
        reason=reason,
        section=f"Laki 1233/2006, {requirement.section}",
        source_file=file,
    )


def business_ids_differ(uploads: list[Upload]) -> bool:
    ids = {read(upload.certificate.business_id) for upload in uploads}
    return len(ids - {None}) > 1


def flag_mismatch(result: RequirementResult) -> RequirementResult:
    if result.status != Status.PASSED:
        return result
    return result.model_copy(
        update={"status": Status.UNCLEAR, "reason": "Asiakirjojen Y-tunnukset eivät täsmää."}
    )


def check_uploads(uploads: list[Upload], check_date: date) -> CheckResult:
    accepted, doubtful, rejected = [], [], []
    for upload in uploads:
        legitimacy, reason = judge_file(upload)
        if legitimacy == Legitimacy.ACCEPTED:
            accepted.append(upload)
        elif legitimacy == Legitimacy.UNCLEAR and can_be_judged(upload):
            doubtful.append((upload, reason))
        else:
            rejected.append(RejectedFile(file=upload.file, reason=reason))

    results = [
        check_requirement(requirement, accepted, doubtful, check_date)
        for requirement in REQUIREMENTS
    ]
    if business_ids_differ(accepted):
        results = [flag_mismatch(result) for result in results]
    return CheckResult(requirements=results, rejected_files=rejected)


def get_verdict(results: list[RequirementResult]) -> Verdict:
    statuses = {result.status for result in results}
    if statuses & {Status.FAILED, Status.MISSING}:
        return Verdict.INCOMPLETE
    if Status.UNCLEAR in statuses:
        return Verdict.UNCLEAR
    return Verdict.PASSED
