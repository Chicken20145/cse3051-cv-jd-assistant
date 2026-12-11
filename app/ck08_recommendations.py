"""Authenticated recommendation runs over the current trusted job catalog."""
import json
import re
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import FastAPI
from pydantic import Field, StringConstraints, ValidationError, model_validator

from app.ck08_jobs import current_jobs
from app.db import connect
from app.models import PositiveId, StrictModel, Title
from app.security import fail, require_role
from ck08.recommend import PROFILE_FIELDS, validate_profile_metadata
from ck08.rerank import RerankingUnavailable


ProfileText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=600)]
PERSONAL_LABEL = re.compile(r"(?:giới\s*tính|quê\s*quán|gender|hometown)\s*[:：=]", re.IGNORECASE)


class Education(StrictModel):
    status: Literal["student", "recent_graduate"]
    year: PositiveId | None
    is_final_year: Annotated[bool, Field(strict=True)] | None


class WorkExperience(StrictModel):
    operator: Literal["eq", "gt", "lt"]
    months: Annotated[int, Field(ge=0, strict=True)]


class ProfileInput(StrictModel):
    skills: ProfileText = ""
    experience: ProfileText = ""
    major: ProfileText = ""
    interest: ProfileText = ""
    education: Education | None = None
    work_experience: WorkExperience | None = None

    @model_validator(mode="after")
    def check_profile(self):
        validate_profile_metadata(self.model_dump())
        if any(PERSONAL_LABEL.search(getattr(self, key))
               or len(getattr(self, key).encode("utf-8")) > 2000 for key in PROFILE_FIELDS):
            raise ValueError("Use professional information only, up to 2000 UTF-8 bytes per field")
        return self


class SourceExcerpt(StrictModel):
    field: Literal["skills", "experience", "major", "interest", "requirements"]
    excerpt: Annotated[str, Field(min_length=3, max_length=240)]


class Evidence(StrictModel):
    profile: SourceExcerpt
    job: SourceExcerpt


class Recommendation(StrictModel):
    job_id: Title
    version: PositiveId
    title: Title
    employer: Title
    rank: Annotated[int, Field(strict=True, ge=1, le=5)]
    similarity: Annotated[float, Field(strict=True, ge=-1, le=1)]
    explanation_status: Literal["grounded", "insufficient_evidence", "unavailable"]
    reason: Annotated[str, Field(max_length=650)] | None
    evidence: Evidence | None


class RecommendationRun(StrictModel):
    id: PositiveId | None = None
    status: Literal["ok", "profile_incomplete", "no_eligible_jobs", "no_match", "embedding_unavailable"]
    results: Annotated[list[Recommendation], Field(max_length=5)]
    missing: list[Literal["skills_or_experience", "major_or_interest"]] = Field(default_factory=list)
    as_of: datetime
    min_similarity: float
    eligible_count: Annotated[int, Field(ge=0)]
    embedding_model: Title | None = None
    explanation_model: Title | None = None
    mode: Literal["local"] = "local"


def verify_results(raw, jobs, profile, threshold, *, reranked=False):
    if raw["status"] not in ("ok", "no_match", "embedding_unavailable"):
        raise ValueError("Unexpected status from recommender")
    results = [Recommendation.model_validate(row) for row in raw["results"]]
    if (raw["status"] == "ok") != bool(results) or len(results) > 5:
        raise ValueError("Invalid recommendation result count")
    versions = {(job["job_id"], job["version"]): job for job in jobs}
    seen = set()
    for rank, result in enumerate(results, 1):
        key = (result.job_id, result.version)
        job = versions[key]
        if (key in seen or result.rank != rank or result.similarity < threshold - 0.0000005
                or (not reranked and rank > 1 and result.similarity > results[rank - 2].similarity)
                or result.title != job["title"] or result.employer != job["employer"]):
            raise ValueError("Invalid ranking or job version")
        seen.add(key)
        if result.explanation_status == "grounded":
            evidence = result.evidence
            if (evidence is None or evidence.job.field != "requirements"
                    or evidence.job.excerpt not in job["requirements"]
                    or evidence.profile.excerpt not in profile.get(evidence.profile.field, "")):
                raise ValueError("Explanation does not cite the input")
            result.reason = f'Hồ sơ ghi "{evidence.profile.excerpt}". Tin tuyển dụng ghi "{evidence.job.excerpt}".'
        elif result.reason is not None or result.evidence is not None:
            raise ValueError("Missing evidence must be explicit")
    return results


def register_recommendations(api: FastAPI, path, User, clock, recommender, threshold, *, reranked=False):
    if type(threshold) not in (float, int) or not -1 <= threshold <= 1:
        raise ValueError("Recommendation threshold must be between -1 and 1")

    @api.post("/api/v1/recommendations", response_model=RecommendationRun, tags=["Recommendations"])
    def recommend_jobs(body: ProfileInput, user: User):
        require_role(user, "student")
        now = clock()
        as_of = datetime.fromtimestamp(now, timezone.utc)
        profile = {key: value for key, value in body.model_dump().items() if value is not None and value != ""}
        missing = [key for key, fields in (
            ("skills_or_experience", ("skills", "experience")),
            ("major_or_interest", ("major", "interest")),
        ) if not any(profile.get(field) for field in fields)]
        common = {"as_of": as_of, "min_similarity": threshold, "eligible_count": 0}
        if missing:
            return RecommendationRun(status="profile_incomplete", results=[], missing=missing, **common)
        with connect(path) as db:
            jobs = current_jobs(db, now)
        if not jobs:
            return RecommendationRun(status="no_eligible_jobs", results=[], **common)
        common["eligible_count"] = len(jobs)
        try:
            raw = recommender(profile, jobs, as_of.isoformat(), min_similarity=threshold)
            run = RecommendationRun(
                status=raw["status"], results=verify_results(raw, jobs, profile, threshold, reranked=reranked),
                embedding_model=raw["embedding_model"], explanation_model=raw["explanation_model"], **common,
            )
        except RerankingUnavailable:
            fail(503, "RERANKING_UNAVAILABLE", "Chưa thể xếp hạng việc làm. Bạn thử lại sau nhé.")
        except OSError:
            return RecommendationRun(status="embedding_unavailable", results=[], **common)
        except (ValidationError, KeyError, TypeError, ValueError, AttributeError):
            fail(502, "INVALID_AI_OUTPUT", "Chưa thể kiểm tra kết quả gợi ý.")
        if run.status == "embedding_unavailable":
            return run
        catalog = json.dumps([[job["job_id"], job["version"]] for job in jobs])
        with connect(path) as db:
            saved = db.execute("""INSERT INTO recommendation_runs
                                  (owner_id,created_at,profile_json,catalog_json,result_json)
                                  VALUES(?,?,?,?,?)""",
                               (user["id"], now, body.model_dump_json(), catalog, run.model_dump_json()))
            run.id = saved.lastrowid
        return run

    @api.get("/api/v1/recommendations/{run_id}", response_model=RecommendationRun, tags=["Recommendations"])
    def read_run(run_id: int, user: User):
        require_role(user, "student")
        with connect(path) as db:
            row = db.execute("SELECT result_json FROM recommendation_runs WHERE id=? AND owner_id=?",
                             (run_id, user["id"])).fetchone()
        if row is None:
            fail(404, "NOT_FOUND", "Không tìm thấy lượt gợi ý.")
        return {**json.loads(row["result_json"]), "id": run_id}
