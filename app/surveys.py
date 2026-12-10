"""UR04 employment survey rounds, responses, and exact aggregate reporting (FR-13, FR-14, DR-01, TC-22, TC-23)."""
import csv
import io
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from fastapi.responses import PlainTextResponse
from pydantic import Field, StringConstraints

from app.db import connect
from app.models import PositiveId, StrictModel, Title
from app.security import fail, require_role

RoundCode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")]


class SurveyRoundInput(StrictModel):
    code: RoundCode
    title: Title
    cohort: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    snapshot_date: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    deadline_at: Annotated[float, Field(gt=0)]
    timezone: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)] = "Asia/Ho_Chi_Minh"
    student_ids: list[PositiveId] = Field(default_factory=list, max_length=5000)


class SurveyResponseInput(StrictModel):
    employment_status: Literal["employed", "unemployed", "unknown"]
    note: Annotated[str, Field(max_length=500)] = ""


def compute_survey_report(db, round_id: int) -> dict:
    rd = db.execute("SELECT * FROM survey_rounds WHERE id=?", (round_id,)).fetchone()
    if rd is None:
        fail(404, "NOT_FOUND", "Không tìm thấy đợt khảo sát.")
    deadline = rd["deadline_at"]
    targets = [r["student_id"] for r in db.execute(
        "SELECT student_id FROM survey_targets WHERE round_id=? ORDER BY student_id", (round_id,)
    ).fetchall()]

    # Exact SQL selection per FR-13 / DR-01 / TC-22:
    # 1) Latest pre-deadline determined response ('employed' | 'unemployed') by max receipt_seq.
    #    A subsequent 'unknown' or late (> deadline) response does NOT override a prior determined response.
    determined_rows = db.execute(
        """SELECT r.student_id, r.employment_status, r.receipt_seq
           FROM survey_responses r
           JOIN (
               SELECT student_id, MAX(receipt_seq) AS max_seq
               FROM survey_responses
               WHERE round_id=? AND received_at<=? AND employment_status IN ('employed','unemployed')
               GROUP BY student_id
           ) latest ON latest.student_id=r.student_id AND latest.max_seq=r.receipt_seq
           WHERE r.round_id=?""",
        (round_id, deadline, round_id),
    ).fetchall()
    determined = {r["student_id"]: r["employment_status"] for r in determined_rows}

    unknown_students = {
        r["student_id"]
        for r in db.execute(
            "SELECT DISTINCT student_id FROM survey_responses "
            "WHERE round_id=? AND received_at<=? AND employment_status='unknown'",
            (round_id, deadline),
        ).fetchall()
    }
    late_students = {
        r["student_id"]
        for r in db.execute(
            "SELECT DISTINCT student_id FROM survey_responses WHERE round_id=? AND received_at>?",
            (round_id, deadline),
        ).fetchall()
    }

    employed = unemployed = unknown = non_responder = late_only = 0
    for sid in targets:
        st = determined.get(sid)
        if st == "employed":
            employed += 1
        elif st == "unemployed":
            unemployed += 1
        elif sid in unknown_students:
            unknown += 1
        else:
            non_responder += 1
            if sid in late_students:
                late_only += 1

    eligible = len(targets)
    valid_determined = employed + unemployed
    emp_rate = round(employed / valid_determined * 100.0, 2) if valid_determined > 0 else None
    resp_rate = round(valid_determined / eligible * 100.0, 2) if eligible > 0 else None

    return {
        "round_id": rd["id"],
        "code": rd["code"],
        "title": rd["title"],
        "cohort": rd["cohort"],
        "snapshot_date": rd["snapshot_date"],
        "deadline_at": rd["deadline_at"],
        "timezone": rd["timezone"],
        "status": rd["status"],
        "eligible_count": eligible,
        "employed_count": employed,
        "unemployed_count": unemployed,
        "valid_determined_count": valid_determined,
        "unknown_count": unknown,
        "non_responder_count": non_responder,
        "late_only_count": late_only,
        "employment_rate": emp_rate,
        "employment_rate_display": "Chưa đủ dữ liệu" if emp_rate is None else f"{emp_rate:.2f}%",
        "valid_response_rate": resp_rate,
        "valid_response_rate_display": "Chưa đủ dữ liệu" if resp_rate is None else f"{resp_rate:.2f}%",
        "chart": {
            "y_origin": 0,
            "unit": "%",
            "definitions": {
                "employment_rate": "Số có việc / Số phản hồi hợp lệ xác định được tình trạng * 100%",
                "valid_response_rate": "Số phản hồi hợp lệ xác định được tình trạng / Tổng đối tượng khảo sát * 100%",
            },
        },
    }


def register_surveys(api: FastAPI, path, User, clock):
    Limit, Offset = Annotated[int, Query(ge=1, le=100)], Annotated[int, Query(ge=0)]

    @api.post("/api/v1/survey-rounds", status_code=201, tags=["Surveys"])
    def create_survey_round(body: SurveyRoundInput, user: User):
        require_role(user, "admin")
        now = clock()
        unique_targets = list(dict.fromkeys(body.student_ids))
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM survey_rounds WHERE code=?", (body.code,)).fetchone():
                fail(409, "DUPLICATE_CODE", "Mã đợt khảo sát đã tồn tại.")
            for sid in unique_targets:
                u = db.execute("SELECT role FROM users WHERE id=?", (sid,)).fetchone()
                if u is None or u["role"] != "student":
                    fail(422, "VALIDATION_ERROR", f"Tài khoản #{sid} không phải sinh viên hợp lệ.")
            cur = db.execute(
                """INSERT INTO survey_rounds(code, title, cohort, snapshot_date, deadline_at, timezone, status, created_by, created_at)
                   VALUES(?,?,?,?,?,?,'open',?,?)""",
                (body.code, body.title, body.cohort, body.snapshot_date, body.deadline_at, body.timezone, user["id"], now),
            )
            rid = cur.lastrowid
            if unique_targets:
                db.executemany(
                    "INSERT INTO survey_targets(round_id, student_id) VALUES(?, ?)",
                    [(rid, sid) for sid in unique_targets],
                )
        return {
            "id": rid, "code": body.code, "title": body.title, "cohort": body.cohort,
            "snapshot_date": body.snapshot_date, "deadline_at": body.deadline_at,
            "timezone": body.timezone, "status": "open", "eligible_count": len(unique_targets),
            "created_at": now,
        }

    @api.post("/api/v1/survey-rounds/{round_id}/close", tags=["Surveys"])
    def close_survey_round(round_id: int, user: User):
        require_role(user, "admin")
        with connect(path) as db:
            row = db.execute("SELECT id, code, status FROM survey_rounds WHERE id=?", (round_id,)).fetchone()
            if row is None:
                fail(404, "NOT_FOUND", "Không tìm thấy đợt khảo sát.")
            db.execute("UPDATE survey_rounds SET status='closed' WHERE id=?", (round_id,))
        return {"id": round_id, "code": row["code"], "status": "closed"}

    @api.get("/api/v1/survey-rounds", tags=["Surveys"])
    def list_survey_rounds(user: User, limit: Limit = 50, offset: Offset = 0):
        require_role(user, "admin", "student")
        with connect(path) as db:
            if user["role"] == "admin":
                rows = db.execute(
                    "SELECT * FROM survey_rounds ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)
                ).fetchall()
            else:
                rows = db.execute(
                    """SELECT r.* FROM survey_rounds r
                       JOIN survey_targets t ON t.round_id=r.id
                       WHERE t.student_id=? ORDER BY r.id DESC LIMIT ? OFFSET ?""",
                    (user["id"], limit, offset),
                ).fetchall()
            items = []
            for r in rows:
                d = dict(r)
                if user["role"] == "student":
                    mine = db.execute(
                        "SELECT receipt_seq, employment_status, received_at FROM survey_responses "
                        "WHERE round_id=? AND student_id=? ORDER BY receipt_seq DESC LIMIT 1",
                        (r["id"], user["id"]),
                    ).fetchone()
                    d["my_latest_response"] = dict(mine) if mine else None
                items.append(d)
        return {"items": items}

    @api.post("/api/v1/survey-rounds/{round_id}/responses", status_code=201, tags=["Surveys"])
    def submit_survey_response(round_id: int, body: SurveyResponseInput, user: User):
        require_role(user, "student")
        now = clock()
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            rd = db.execute("SELECT id, status, deadline_at FROM survey_rounds WHERE id=?", (round_id,)).fetchone()
            if rd is None:
                fail(404, "NOT_FOUND", "Không tìm thấy đợt khảo sát.")
            if rd["status"] != "open":
                fail(409, "ROUND_CLOSED", "Đợt khảo sát đã đóng.")
            in_target = db.execute(
                "SELECT 1 FROM survey_targets WHERE round_id=? AND student_id=?",
                (round_id, user["id"]),
            ).fetchone()
            if in_target is None:
                fail(403, "FORBIDDEN", "Bạn không thuộc danh sách đối tượng của đợt khảo sát này.")
            next_seq = db.execute(
                "SELECT COALESCE(MAX(receipt_seq), 0) + 1 FROM survey_responses WHERE round_id=?",
                (round_id,),
            ).fetchone()[0]
            cur = db.execute(
                "INSERT INTO survey_responses(round_id, student_id, receipt_seq, employment_status, note, received_at) "
                "VALUES(?,?,?,?,?,?)",
                (round_id, user["id"], next_seq, body.employment_status, body.note.strip(), now),
            )
        return {
            "id": cur.lastrowid, "round_id": round_id, "student_id": user["id"],
            "receipt_seq": next_seq, "employment_status": body.employment_status,
            "received_at": now, "on_time": now <= rd["deadline_at"],
        }

    @api.get("/api/v1/survey-rounds/{round_id}/report", tags=["Surveys"])
    def get_survey_report(round_id: int, user: User):
        require_role(user, "admin")
        with connect(path) as db:
            return compute_survey_report(db, round_id)

    @api.get("/api/v1/survey-rounds/{round_id}/report.csv", tags=["Surveys"])
    def export_survey_report_csv(round_id: int, user: User):
        require_role(user, "admin")
        with connect(path) as db:
            rep = compute_survey_report(db, round_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "code", "title", "cohort", "snapshot_date", "status",
            "eligible_count", "employed_count", "unemployed_count", "valid_determined_count",
            "unknown_count", "non_responder_count", "late_only_count",
            "employment_rate", "valid_response_rate",
        ])
        writer.writerow([
            rep["code"], rep["title"], rep["cohort"], rep["snapshot_date"], rep["status"],
            rep["eligible_count"], rep["employed_count"], rep["unemployed_count"], rep["valid_determined_count"],
            rep["unknown_count"], rep["non_responder_count"], rep["late_only_count"],
            rep["employment_rate_display"], rep["valid_response_rate_display"],
        ])
        return PlainTextResponse(buf.getvalue(), media_type="text/csv; charset=utf-8")
