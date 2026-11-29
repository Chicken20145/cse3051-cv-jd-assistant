"""Versioned job submissions and the backend-owned screening gate."""
import json
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import FastAPI
from pydantic import AwareDatetime, Field, field_validator, model_validator

from app.db import connect
from app.models import StrictModel, Title
from app.security import fail, require_role


Amount = Annotated[int, Field(ge=0, strict=True)]


class Pay(StrictModel):
    status: Literal["specified", "negotiable", "not_stated"]
    min_amount: Amount | None = None
    max_amount: Amount | None = None
    currency: Title | None = None
    period: Title | None = None

    @model_validator(mode="after")
    def valid_range(self):
        low, high = self.min_amount, self.max_amount
        if (self.status == "specified") != (low is not None or high is not None):
            raise ValueError("Amount and status must agree")
        if low is not None and high is not None and low > high:
            raise ValueError("Invalid amount range")
        return self


class Experience(StrictModel):
    status: Literal["not_required", "preferred", "required", "not_stated"]
    min_months: Amount | None = None

    @model_validator(mode="after")
    def consistent_months(self):
        if self.min_months is not None and self.status not in ("preferred", "required"):
            raise ValueError("Months must correspond to a requirement or preference")
        return self


class Fee(StrictModel):
    status: Literal["yes", "no", "unknown"]
    amount: Amount | None = None
    note: Title | None = None

    @model_validator(mode="after")
    def consistent_amount(self):
        if self.status == "yes" and self.note is None:
            raise ValueError("Describe the required fee")
        if self.amount is not None and self.status != "yes":
            raise ValueError("Fee amount requires known fee")
        return self


JobText = Annotated[str, Field(min_length=1, max_length=600)]
JobId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")]


class JobInput(StrictModel):
    title: Title
    employer: Title
    job_type: Title
    description: JobText
    requirements: JobText
    location: Title | None = None
    work_mode: Title | None = None
    expires_at: AwareDatetime
    apply_channel: Title
    fee: Fee
    salary: Pay
    allowance: Pay
    experience: Experience

    @field_validator("expires_at", mode="before")
    @classmethod
    def require_iso_datetime(cls, value):
        if not isinstance(value, (str, datetime)):
            raise ValueError("Use an ISO 8601 date and time with a time zone")
        return value

    @model_validator(mode="after")
    def valid_text(self):
        self.description = self.description.strip()
        self.requirements = self.requirements.strip()
        if not self.description or not self.requirements or len(self.requirements.encode("utf-8")) > 2000:
            raise ValueError("Description and requirements need text; requirements max 2000 UTF-8 bytes")
        if not (self.location or self.work_mode):
            raise ValueError("Location or work mode is required")
        return self


class JobSubmission(StrictModel):
    job_id: JobId
    version: Annotated[int, Field(gt=0)]
    state: Literal["pending_screening", "held_for_review", "pending_approval"]
    published: Literal[False]


def current_jobs(db, now):
    rows = db.execute("""
        SELECT j.job_id, j.version, j.data_json
        FROM job_versions j
        JOIN (SELECT job_id, MAX(version) AS version FROM job_versions
              WHERE state='approved' GROUP BY job_id) active
          ON active.job_id=j.job_id AND active.version=j.version
        WHERE j.expires_at>? ORDER BY j.job_id
    """, (now,))
    return [{**json.loads(row["data_json"]), "job_id": row["job_id"], "version": row["version"],
             "approved": True, "published": True} for row in rows]


def seed_jobs(db, now):
    expires = datetime.fromtimestamp(now + 30 * 86400, timezone.utc)
    for job_id, tech in (("backend-open", "Python, FastAPI, SQL"), ("data-intern", "Excel, SQL và thống kê")):
        job = JobInput(
            title="Thực tập Backend" if job_id == "backend-open" else "Thực tập phân tích dữ liệu",
            employer="Doanh nghiệp mẫu", job_type="internship", description="Hỗ trợ nhóm làm dự án.",
            requirements="Biết " + tech + ".", location="Hà Nội", work_mode="onsite",
            expires_at=expires, apply_channel="internal", fee=Fee(status="no"),
            salary=Pay(status="not_stated"), allowance=Pay(status="not_stated"),
            experience=Experience(status="not_stated"),
        )
        db.execute("""INSERT OR IGNORE INTO job_versions
                      (job_id,version,owner_id,expires_at,state,data_json)
                      VALUES(?,1,3,?,'approved',?)""", (job_id, expires.timestamp(), job.model_dump_json()))


def screen_version(path, job, screen, threshold):
    try:
        result = screen(job.copy())
        score = result["risk_score"]
        if (result["job_id"] != job["job_id"] or type(result["version"]) is not int
                or result["version"] != job["version"] or type(score) not in (int, float)
                or not 0 <= score <= 1):
            return "pending_screening"
        held = score >= threshold
        if result["decision"] != ("hold_for_review" if held else "pass_screening"):
            return "pending_screening"
        points = result.get("signal_points", {})
        if not isinstance(points, dict) or len(points) > 20 or any(
            not isinstance(key, str) or not 0 < len(key) <= 100 or type(value) is not int
            or not 0 <= value <= 100 for key, value in points.items()
        ):
            return "pending_screening"
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, AttributeError):
        return "pending_screening"

    state = "held_for_review" if held else "pending_approval"
    evidence = json.dumps({"risk_score": score, "threshold": threshold, "signal_points": points})
    with connect(path) as db:
        changed = db.execute("""UPDATE job_versions SET state=?,screening_json=?
                               WHERE job_id=? AND version=? AND state='pending_screening'""",
                             (state, evidence, job["job_id"], job["version"]))
        return state if changed.rowcount else "pending_screening"


def register_job_versions(api: FastAPI, path, User, clock, screen, threshold):
    if screen is not None and (type(threshold) not in (int, float) or not 0 <= threshold <= 1):
        raise ValueError("Configure an M9 threshold from 0 to 1 before enabling the screener")

    @api.post("/api/v1/job-versions/{job_id}", response_model=JobSubmission,
              status_code=201, tags=["Recruitment"])
    def submit_job_version(job_id: JobId, body: JobInput, user: User):
        require_role(user, "reviewer")
        deadline = body.expires_at.timestamp()
        if deadline <= clock():
            fail(422, "INVALID_DEADLINE", "Hạn ứng tuyển phải nằm trong tương lai.")
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("""SELECT owner_id,version FROM job_versions WHERE job_id=?
                                     ORDER BY version DESC LIMIT 1""", (job_id,)).fetchone()
            if previous and previous["owner_id"] != user["id"]:
                fail(403, "FORBIDDEN", "Bạn chỉ có thể cập nhật tin do mình quản lý.")
            version = previous["version"] + 1 if previous else 1
            db.execute("""INSERT INTO job_versions (job_id,version,owner_id,expires_at,state,data_json)
                          VALUES(?,?,?,?,'pending_screening',?)""",
                       (job_id, version, user["id"], deadline, body.model_dump_json()))
        state = "pending_screening"
        if screen is not None:
            job = {**body.model_dump(mode="json"), "job_id": job_id, "version": version}
            state = screen_version(path, job, screen, threshold)
        return {"job_id": job_id, "version": version, "state": state, "published": False}
