"""Judges what a file claims to be. It cannot tell whether the file is genuine."""

from enum import StrEnum

from app.documents.schemas import DocumentType, FileCheck, Upload
from app.rules.common import MIN_CONFIDENCE

# The "Esimerkki" issuers are invented, for the example documents.
ACCEPTED_ISSUERS = {
    DocumentType.TAX: ["Verohallinto"],
    DocumentType.TRADE_REGISTER: ["PRH", "Patentti- ja rekisterihallitus"],
    DocumentType.PENSION_INSURANCE: [
        "Ilmarinen",
        "Keskinäinen Eläkevakuutusyhtiö Ilmarinen",
        "Varma",
        "Keskinäinen työeläkevakuutusyhtiö Varma",
        "Elo",
        "Keskinäinen Työeläkevakuutusyhtiö Elo",
        "Veritas",
        "Eläkevakuutusosakeyhtiö Veritas",
        "Esimerkkieläke",
    ],
    DocumentType.ACCIDENT_INSURANCE: [
        "LähiTapiola",
        "If",
        "Pohjola Vakuutus",
        "Fennia",
        "Turva",
        "Pohjantähti",
        "Esimerkkivakuutus",
    ],
}


class Legitimacy(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    UNCLEAR = "unclear"


def normalize(name: str) -> str:
    return " ".join(name.split()).casefold()


def is_accepted_issuer(document_type: DocumentType, issuer: str) -> bool:
    accepted = ACCEPTED_ISSUERS.get(document_type, [])
    return normalize(issuer) in {normalize(name) for name in accepted}


def judge_check(check: FileCheck) -> tuple[Legitimacy, str]:
    """What the checker's answer alone tells about a file."""
    document_type, issuer = check.document_type, check.issuer
    if document_type.value is None:
        return Legitimacy.REJECTED, "Tiedoston tyyppiä ei tunnistettu."
    if issuer.value is None:
        return Legitimacy.REJECTED, "Tiedostosta ei löytynyt antajaa."
    if min(document_type.confidence, issuer.confidence) < MIN_CONFIDENCE:
        return Legitimacy.UNCLEAR, "Tiedoston tyyppiä tai antajaa ei voitu varmistaa."
    if document_type.value == DocumentType.OTHER:
        return Legitimacy.REJECTED, "Tiedosto ei ole mikään tarkistettavista asiakirjoista."
    if not is_accepted_issuer(document_type.value, issuer.value):
        return Legitimacy.REJECTED, "Antaja ei voi antaa tällaista asiakirjaa."
    return Legitimacy.ACCEPTED, ""


def judge_file(upload: Upload) -> tuple[Legitimacy, str]:
    legitimacy, reason = judge_check(upload.check)
    if legitimacy != Legitimacy.ACCEPTED:
        return legitimacy, reason
    certificate, document_type = upload.certificate, upload.check.document_type.value
    if certificate is None or certificate.document_type != document_type:
        return Legitimacy.UNCLEAR, "Tiedoston tyypistä saatiin kaksi eri tulkintaa."
    return Legitimacy.ACCEPTED, ""
