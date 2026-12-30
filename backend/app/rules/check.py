from datetime import date

from app.documents.schemas import (
    CheckResult,
    DocumentType,
    RejectedFile,
    RequirementResult,
    RuleCheck,
    Status,
    Upload,
    Verdict,
)
from app.rules.common import LAW, PASSED, judge_certificate, read, rule_check, shown
from app.rules.legitimacy import Legitimacy, judge_file
from app.rules.requirements import REQUIREMENTS, Requirement
from app.rules.second_reading import check_second_reading

def claimed_types(upload: Upload) -> set[DocumentType]:
    certificate_type = upload.certificate.document_type if upload.certificate else None
    return {upload.check.document_type.value, certificate_type}


def can_be_judged(upload: Upload) -> bool:
    return any(requirement.document_type in claimed_types(upload) for requirement in REQUIREMENTS)


def check_found(requirement: Requirement, upload: Upload | None) -> RuleCheck:
    if upload is None:
        label = "Todistus"
        outcome = Status.NOT_CHECKED, "Tähän vaatimukseen ei ladattu todistusta."
        explanation = outcome[1]
    else:
        label = "Todistus löytyi"
        outcome = PASSED
        explanation = f"Todistus löytyi tiedostosta {upload.file}."
    return rule_check(label, outcome, explanation, f"{LAW}, {requirement.section}")


def check_issuer(upload: Upload) -> RuleCheck:
    explanation = shown("issuer", upload.check.issuer)
    return rule_check("Antaja voi antaa tällaisen todistuksen", PASSED, explanation)


def check_doubt(upload: Upload, why: str) -> RuleCheck:
    explanation = (
        f"Tiedosto {upload.file}: {why} "
        f"{shown('document_type', upload.check.document_type)} "
        f"{shown('issuer', upload.check.issuer)}"
    )
    label = "Tiedoston tyyppi ja antaja on varmistettu"
    return rule_check(label, (Status.UNCLEAR, why), explanation)


def check_pages(upload: Upload) -> RuleCheck:
    pages = ", ".join(str(number) for number in upload.pages_without_text)
    outcome = Status.UNCLEAR, "Kaikilta sivuilta ei voitu lukea tekstiä."
    explanation = f"Tiedoston {upload.file} sivuilta {pages} ei löytynyt tekstiä, joten niitä ei luettu."
    return rule_check("Kaikki sivut voitiin lukea", outcome, explanation)


def check_reading(upload: Upload) -> list[RuleCheck]:
    checks = []
    if upload.pages_without_text:
        checks.append(check_pages(upload))
    if upload.second_reading:
        checks.append(check_second_reading(upload.certificate, upload.second_reading))
    return checks


def judge_accepted(
    requirement: Requirement, upload: Upload | None, check_date: date
) -> tuple[Status, str, list[RuleCheck]]:
    found = check_found(requirement, upload)
    if upload is None:
        return found.status, found.reason, [found]
    status, reason, checks = judge_certificate(upload.certificate, check_date, requirement.judge)
    reading = check_reading(upload)
    doubt = next((check for check in reading if check.status != Status.PASSED), None)
    if doubt and status == Status.PASSED:
        status, reason = doubt.status, doubt.reason
    return status, reason, [found, check_issuer(upload), *checks, *reading]


def check_requirement(
    requirement: Requirement,
    accepted: list[Upload],
    doubtful: list[tuple[Upload, str]],
    check_date: date,
) -> RequirementResult:
    # The upload gate lets in at most one accepted file of a type.
    of_type = (u for u in accepted if u.certificate.document_type == requirement.document_type)
    upload = next(of_type, None)
    status, reason, checks = judge_accepted(requirement, upload, check_date)
    file = upload.file if upload else None
    doubts = [(u, why) for u, why in doubtful if requirement.document_type in claimed_types(u)]
    if doubts:
        # A doubtful file was found, so this requirement was not simply left out.
        if upload is None:
            checks = []
        checks += [check_doubt(u, why) for u, why in doubts]
    if doubts and status != Status.FAILED:
        doubtful_upload, reason = doubts[0]
        status, file = Status.UNCLEAR, doubtful_upload.file
    return RequirementResult(
        name=requirement.name,
        status=status,
        reason=reason,
        section=f"{LAW}, {requirement.section}",
        source_file=file,
        checks=checks,
    )


def business_ids_differ(uploads: list[Upload]) -> bool:
    ids = {read(upload.certificate.business_id) for upload in uploads}
    return len(ids - {None}) > 1


def list_values(uploads: list[Upload], name: str) -> str:
    values = ((upload.file, read(getattr(upload.certificate, name))) for upload in uploads)
    return ", ".join(f"{file} {value}" for file, value in values if value)


def check_matching_ids(uploads: list[Upload]) -> RuleCheck:
    outcome = Status.FAILED, "Asiakirjojen Y-tunnukset eivät täsmää."
    explanation = f"Asiakirjoissa on eri Y-tunnukset: {list_values(uploads, 'business_id')}."
    return rule_check("Y-tunnukset täsmäävät", outcome, explanation)


def flag_mismatch(result: RequirementResult, mismatch: RuleCheck) -> RequirementResult:
    changes = {"checks": [*result.checks, mismatch]}
    if result.status != Status.FAILED:
        changes |= {"status": mismatch.status, "reason": mismatch.reason}
    return result.model_copy(update=changes)


def name_warnings(uploads: list[Upload]) -> list[str]:
    names = {read(upload.certificate.company_name) for upload in uploads}
    if len(names - {None}) <= 1:
        return []
    listed = list_values(uploads, "company_name")
    return [f"Yrityksen nimi ei ole sama kaikissa asiakirjoissa: {listed}."]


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
        mismatch = check_matching_ids(accepted)
        accepted_types = {upload.certificate.document_type for upload in accepted}
        results = [
            flag_mismatch(result, mismatch) if requirement.document_type in accepted_types else result
            for requirement, result in zip(REQUIREMENTS, results)
        ]
    return CheckResult(
        requirements=results, rejected_files=rejected, warnings=name_warnings(accepted)
    )


def get_verdict(results: list[RequirementResult]) -> Verdict:
    statuses = {result.status for result in results}
    """Covers only what was checked: the statuses tell which requirements were not."""
    if Status.FAILED in statuses:
        return Verdict.INCOMPLETE
    if Status.UNCLEAR in statuses:
        return Verdict.UNCLEAR
    if Status.PASSED in statuses:
        return Verdict.PASSED
    return Verdict.NOT_CHECKED
