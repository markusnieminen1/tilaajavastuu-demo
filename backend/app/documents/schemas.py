from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, ClassVar, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

T = TypeVar("T")
Euros = Annotated[Decimal, Field(ge=0)]


class Extracted(BaseModel, Generic[T]):
    value: T | None
    confidence: float = Field(ge=0, le=1)


class DocumentType(StrEnum):
    ACCIDENT_INSURANCE = "accident_insurance"
    TAX = "tax"
    PENSION_INSURANCE = "pension_insurance"
    TRADE_REGISTER = "trade_register"
    OTHER = "other"


class TaxCertificateKind(StrEnum):
    TAXES_PAID = "taxes_paid"
    TAX_DEBT = "tax_debt"


class FileCheck(BaseModel):
    """What the checker reads a file to be."""

    document_type: Extracted[DocumentType]
    issuer: Extracted[str]


class Certificate(BaseModel):
    document_type: ClassVar[DocumentType]
    company_name: Extracted[str]
    business_id: Extracted[str]
    issued_on: Extracted[date]


class AccidentInsuranceCertificate(Certificate):
    document_type = DocumentType.ACCIDENT_INSURANCE
    insured: Extracted[bool]
    valid_from: Extracted[date]
    valid_until: Extracted[date]
    until_further_notice: Extracted[bool]


class TaxCertificate(Certificate):
    document_type = DocumentType.TAX
    kind: Extracted[TaxCertificateKind]
    tax_debt: Extracted[Euros]
    returns_missing: Extracted[bool]
    payment_arrangement: Extracted[bool]


class PensionInsuranceCertificate(Certificate):
    document_type = DocumentType.PENSION_INSURANCE
    insured: Extracted[bool]
    unpaid_premiums: Extracted[Euros]
    payment_agreement: Extracted[bool]


class TradeRegisterExtract(Certificate):
    document_type = DocumentType.TRADE_REGISTER
    bankruptcy: Extracted[bool]
    liquidation: Extracted[bool]
    restructuring: Extracted[bool]
    removed: Extracted[bool]


class Extraction(BaseModel):
    """What the extractor reads from a file."""

    certificate: (
        AccidentInsuranceCertificate
        | TaxCertificate
        | PensionInsuranceCertificate
        | TradeRegisterExtract
        | None
    )


class ModelCall(BaseModel):
    """One answer of a model, as saved in the trace."""

    output: dict
    model: str
    prompt_version: str
    # Prompt tokens that were neither read from nor written to the cache
    input_tokens: int
    output_tokens: int
    cache_write_5m_tokens: int = 0
    cache_write_1h_tokens: int = 0
    cache_read_tokens: int = 0
    # None when the model has no known price
    cost_usd: float | None = None


class Upload(BaseModel):
    file: str
    check: FileCheck
    certificate: (
        AccidentInsuranceCertificate
        | TaxCertificate
        | PensionInsuranceCertificate
        | TradeRegisterExtract
        | None
    )
    pages_without_text: list[int] = []
    # None when no second model has read the file
    second_reading: Extraction | None = None


class Status(StrEnum):
    FAILED = "failed"
    NOT_CHECKED = "not_checked"
    UNCLEAR = "unclear"
    PASSED = "passed"


class Verdict(StrEnum):
    INCOMPLETE = "incomplete"
    UNCLEAR = "unclear"
    PASSED = "passed"
    NOT_CHECKED = "not_checked"


class ApiModel(BaseModel):
    """Sent to the UI with camelCase keys."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class RuleCheck(ApiModel):
    """One thing a requirement was checked for, explained to the user."""

    label: str
    status: Status
    explanation: str
    # None for the demo's own checks
    section: str | None = None
    # The requirement's reason when this check decides it
    reason: str = Field(default="", exclude=True)


class RequirementResult(ApiModel):
    name: str
    status: Status
    reason: str
    section: str
    source_file: str | None
    checks: list[RuleCheck]


class RejectedFile(ApiModel):
    file: str
    reason: str


class CheckResult(BaseModel):
    requirements: list[RequirementResult]
    rejected_files: list[RejectedFile]
    warnings: list[str]


class ExtractedValue(ApiModel):
    file: str
    field: str
    value: str
    requirement: str


class TokenUsage(ApiModel):
    calls: int
    # Cached tokens included
    input_tokens: int
    output_tokens: int
    cost_usd: float | None


class ModelUsage(TokenUsage):
    model: str


class UsageSummary(ApiModel):
    models: list[ModelUsage]
    total: TokenUsage


class RunResult(ApiModel):
    verdict: Verdict
    requirements: list[RequirementResult]
    rejected_files: list[RejectedFile]
    extracted_values: list[ExtractedValue]
    warnings: list[str]
    usage: UsageSummary | None = None


class AnswerPart(ApiModel):
    text: str
    # Numbers of the sources this part cites
    sources: list[int]


class AnswerSource(ApiModel):
    number: int
    source: str
    section: str | None
    title: str | None
    url: str | None
    quote: str


class Answer(ApiModel):
    question: str
    parts: list[AnswerPart]
    sources: list[AnswerSource]
    # None for answers saved by an earlier version
    usage: UsageSummary | None = None
