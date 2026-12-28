import pytest

from app.documents.schemas import DocumentType, Extracted, FileCheck
from app.rules.common import MIN_CONFIDENCE
from app.rules.legitimacy import Legitimacy, judge_file
from examples.cases import pension_insurance, sure, tax

LOW = MIN_CONFIDENCE - 0.01


def judged(upload, document_type=None, issuer=None, certificate="keep"):
    check = FileCheck(
        document_type=document_type or upload.check.document_type,
        issuer=issuer or upload.check.issuer,
    )
    changes = {"check": check}
    if certificate != "keep":
        changes["certificate"] = certificate
    return judge_file(upload.model_copy(update=changes))[0]


def test_right_issuer_is_accepted():
    assert judged(tax()) == Legitimacy.ACCEPTED


@pytest.mark.parametrize(
    "issuer", ["keskinäinen  työeläkevakuutusyhtiö ELO", "Varma", "Esimerkkieläke"]
)
def test_issuer_name_ignores_case_and_spacing(issuer):
    assert judged(pension_insurance(), issuer=sure(issuer)) == Legitimacy.ACCEPTED


@pytest.mark.parametrize(
    "changes",
    [
        {"issuer": sure("Varma")},
        {"issuer": sure("Verohallinto Oy")},
        {"issuer": sure(None)},
        {"document_type": sure(DocumentType.OTHER)},
        {"document_type": sure(None)},
    ],
)
def test_wrong_file_is_rejected(changes):
    assert judged(tax(), **changes) == Legitimacy.REJECTED


@pytest.mark.parametrize(
    "changes",
    [
        {"issuer": Extracted(value="Verohallinto", confidence=LOW)},
        {"document_type": Extracted(value=DocumentType.TAX, confidence=LOW)},
        {"certificate": None},
        {"certificate": pension_insurance().certificate},
    ],
)
def test_doubtful_file_is_unclear(changes):
    assert judged(tax(), **changes) == Legitimacy.UNCLEAR
