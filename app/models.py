from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
PositiveId = Annotated[int, Field(gt=0, strict=True)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class UserOut(StrictModel):
    id: int
    role: Literal["student", "reviewer", "admin"]
    username: str | None = None


class DocumentInput(StrictModel):
    kind: Literal["cv", "jd", "source"]
    title: Title
    text: Text


class DocumentOut(DocumentInput):
    id: int
    owner_id: int
    version: int


class DocumentList(StrictModel):
    items: list[DocumentOut]
    total: int
    limit: int
    offset: int


class Pair(StrictModel):
    cv_id: PositiveId
    jd_id: PositiveId


class ApplicationInput(Pair):
    confirmation_token: Annotated[str, Field(max_length=200)] | None = None


class ConfirmationOut(StrictModel):
    confirmation_token: str
    action: Literal["create_application"]
    parameters: Pair
    expires_at: float


class ApplicationOut(Pair):
    id: int
    user_id: int
    created_at: float


class ApplicationList(StrictModel):
    items: list[ApplicationOut]
    total: int
    limit: int
    offset: int


class ReadToolArgs(StrictModel):
    document_id: PositiveId


class ToolInput(StrictModel):
    name: Literal["get_cv", "get_jd", "create_application", "create_application_draft"]
    arguments: dict


class Criterion(StrictModel):
    criterion: Title
    label: Literal["met", "partial", "insufficient_evidence"]
    cv_evidence: Annotated[str, Field(max_length=2000)]
    explanation: Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class TokenUsage(StrictModel):
    prompt_tokens: Annotated[int, Field(ge=0)]
    completion_tokens: Annotated[int, Field(ge=0)]
    total_tokens: Annotated[int, Field(ge=0)]
    source: Literal["ollama", "estimated", "none"]


class EvaluationResult(StrictModel):
    score: Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
    criteria: Annotated[list[Criterion], Field(min_length=1, max_length=30)]
    suggestions: Annotated[list[Title], Field(max_length=20)]
    model_id: Title
    rubric_version: Title
    mode: Literal["local", "cloud"]
    token_usage: TokenUsage | None = None


class EvaluationOut(Pair):
    id: int
    user_id: int
    cv_version: int
    jd_version: int
    result: EvaluationResult
    created_at: float


class AnswerInput(StrictModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Citation(StrictModel):
    document_id: PositiveId
    version: PositiveId
    # Whole-document references only until B supplies a validated structured section registry.
    section: Literal["document"]
    quote: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class AnswerOut(StrictModel):
    answer: Text
    abstained: bool
    citations: Annotated[list[Citation], Field(max_length=10)]
    model_id: Title
    mode: Literal["local", "cloud"]
    token_usage: TokenUsage | None = None

    @model_validator(mode="after")
    def supported_or_abstained(self):
        if self.abstained == bool(self.citations):
            raise ValueError("Answered content needs citations; abstention must not claim sources")
        return self


class AuditOut(StrictModel):
    id: int
    user_id: int | None
    action: str
    status: int
    created_at: float


class AuditList(StrictModel):
    items: list[AuditOut]
    total: int
    limit: int
    offset: int


class HealthOut(StrictModel):
    status: Literal["ok"]
    ai_ready: bool
    mode: Literal["local_demo"]


class MetricsOut(StrictModel):
    cv_count: int
    jd_count: int
    application_count: int
    unit: Literal["records"]


class ErrorInfo(StrictModel):
    code: str
    message: str


class ErrorOut(StrictModel):
    error: ErrorInfo
