"""Which uploads are refused: only the four documents are taken, at most one of each."""

from app.documents.schemas import FileCheck, RejectedFile
from app.rules.legitimacy import Legitimacy, judge_check

NO_TEXT = "Tiedostossa ei ole luettavaa tekstiä, esimerkiksi skannattu kuva."


def refused_files(checks: dict[str, FileCheck | None]) -> list[RejectedFile]:
    """A file without text has no check. A doubtful reading is left for the run."""
    reasons, files_by_type = {}, {}
    for file, check in checks.items():
        if check is None:
            reasons[file] = NO_TEXT
            continue
        legitimacy, reason = judge_check(check)
        if legitimacy == Legitimacy.REJECTED:
            reasons[file] = reason
        elif legitimacy == Legitimacy.ACCEPTED:
            files_by_type.setdefault(check.document_type.value, []).append(file)
    for files in files_by_type.values():
        if len(files) > 1:
            reason = f"Samaa asiakirjaa saa olla vain yksi: {', '.join(files)}."
            reasons |= dict.fromkeys(files, reason)
    return [RejectedFile(file=file, reason=reasons[file]) for file in checks if file in reasons]
