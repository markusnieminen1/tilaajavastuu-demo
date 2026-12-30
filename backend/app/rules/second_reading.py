"""Compares what two models read from the same document."""

from app.documents.schemas import Certificate, Extraction, RuleCheck, Status
from app.rules.common import PASSED, rule_check
from app.rules.display import LABELS, display_value
from app.rules.legitimacy import normalize

LABEL = "Kaksi mallia luki samat tiedot"
DIFFERENT = (Status.UNCLEAR, "Kaksi mallia luki asiakirjasta eri tietoja.")


def is_same(first, second) -> bool:
    if isinstance(first, str) and isinstance(second, str):
        return normalize(first) == normalize(second)
    return first == second


def display_reading(value) -> str:
    return "ei ilmoitettu" if value is None else display_value(value)


def list_differences(first: Certificate, second: Certificate) -> list[str]:
    pairs = ((name, field.value, getattr(second, name).value) for name, field in first)
    return [
        f"{LABELS[name]}: {display_reading(a)} / {display_reading(b)}"
        for name, a, b in pairs
        if not is_same(a, b)
    ]


def check_second_reading(certificate: Certificate, second: Extraction) -> RuleCheck:
    if type(second.certificate) is not type(certificate):
        return rule_check(LABEL, DIFFERENT, "Toinen malli ei tunnistanut samaa asiakirjaa.")
    differences = list_differences(certificate, second.certificate)
    if differences:
        explanation = f"Ensimmäinen / toinen malli: {'; '.join(differences)}."
        return rule_check(LABEL, DIFFERENT, explanation)
    return rule_check(LABEL, PASSED, "Toinen malli luki PDF:n sivut erikseen ja sai samat tiedot.")
