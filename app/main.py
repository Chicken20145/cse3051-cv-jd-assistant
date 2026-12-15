import json
import logging
import os
import time
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth import register_auth
from app.ck08_jobs import register_job_versions
from app.ck08_recommendations import register_recommendations
from app.cv_portal import (
    ApplicationDraftToolInput, create_application_draft,
    ensure_job_applications_table, register_cv_portal,
)
from app.db import connect, initialize
from app.pdf_import import extract_pdf_text
from app.surveys import register_surveys
from app.models import (
    AnswerInput, AnswerOut, ApplicationInput, ApplicationList, ApplicationOut,
    AuditList, ConfirmationOut, DocumentInput, DocumentList, DocumentOut,
    ErrorOut, EvaluationOut, EvaluationResult, HealthOut, Pair, ReadToolArgs,
    ToolInput, UserOut, MetricsOut,
)
from app.security import (
    authenticate, checked_pair, create_application, document, fail,
    prepare_confirmation, require_role,
)


from ck08.recommend import recommend as recommend_local


def create_app(database_path="var/demo.sqlite3", *, clock=time.time, ai=None,
               recommender=recommend_local, recommendation_threshold=0.65,
               screening=None, screening_threshold=None, recommendation_reranked=False):
    initialize(database_path)
    api = FastAPI(title="CSE3051 — CV/JD API (phần A)", version="0.1.0",
                  description="Chỉ dữ liệu tổng hợp. Ghi ứng tuyển là mô phỏng và cần xác nhận.",
                  responses={code: {"model": ErrorOut} for code in (401, 403, 404, 409, 413, 415, 422, 500, 502, 503)})
    api.state.ai = ai
    api.state.database_path = str(database_path)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )
    bearer = HTTPBearer(auto_error=False)

    def current_user(request: Request,
                     credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        user = authenticate(database_path, credential, clock(), request=request)
        request.state.actor = user["id"]
        return user

    User = Annotated[dict, Depends(current_user)]
    Limit = Annotated[int, Query(ge=1, le=100)]
    Offset = Annotated[int, Query(ge=0)]

    @api.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        detail = exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail)}
        return JSONResponse({"error": detail}, status_code=exc.status_code,
                            headers={"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None)

    @api.exception_handler(RequestValidationError)
    @api.exception_handler(ValidationError)
    async def validation_error(request, exc):
        # Never echo untrusted values, tokens or document text in errors.
        return JSONResponse({"error": {"code": "VALIDATION_ERROR", "message": "Dữ liệu không hợp lệ hoặc có tham số thừa."}}, status_code=422)

    @api.exception_handler(Exception)
    async def unexpected_error(request, exc):
        return JSONResponse({"error": {"code": "INTERNAL_ERROR", "message": "Lỗi nội bộ; chưa xác nhận thao tác thành công."}}, status_code=500)

    @api.middleware("http")
    async def audit_and_headers(request: Request, call_next):
        if (request.headers.get("content-length", "").isdigit()
                and int(request.headers["content-length"]) > 3 * 1024 * 1024):
            response = JSONResponse({"error": {"code": "PAYLOAD_TOO_LARGE", "message": "Yêu cầu quá lớn."}}, status_code=413)
        else:
            response = await call_next(request)
        if request.url.path.startswith("/api/v1/"):
            route = request.scope.get("route")
            action = request.method + " " + getattr(route, "path", "/unmatched")
            tool = getattr(request.state, "tool_name", None)
            if tool:
                action += " " + tool
            with connect(database_path) as db:
                db.execute("INSERT INTO audit_events(user_id,action,status,created_at) VALUES(?,?,?,?)",
                           (getattr(request.state, "actor", None), action[:160], response.status_code, clock()))
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.get("/health", response_model=HealthOut, tags=["Status"])
    def health():
        return {"status": "ok", "ai_ready": api.state.ai is not None, "mode": "local_demo"}

    api.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

    @api.get("/", include_in_schema=False)
    def home():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @api.get("/api/v1/me", response_model=UserOut, tags=["Identity"])
    def me(user: User):
        return {"id": user["id"], "role": user["role"], "username": user.get("username")}

    register_auth(api, database_path, User, clock)
    register_recommendations(api, database_path, User, clock, recommender, recommendation_threshold,
                             reranked=recommendation_reranked)
    register_job_versions(api, database_path, User, clock, screening, screening_threshold)
    register_cv_portal(api, database_path, User, clock)
    register_surveys(api, database_path, User, clock)

    recommendation_samples = json.loads(
        (Path(__file__).parent / "recommendation_samples.json").read_text(encoding="utf-8")
    )

    @api.get("/api/v1/demo/recommendations/{scenario}", tags=["Demo"])
    def demo_recommendations(
        scenario: Literal["grounded", "no-match", "insufficient-evidence"],
        user: User,
    ):
        """Chỉ đọc kết quả gợi ý mẫu tổng hợp; chưa gọi mô hình."""
        return recommendation_samples[scenario]

    def _check_doc_permission(kind: str, user: dict):
        if kind == "cv":
            require_role(user, "student")
        elif kind == "jd":
            require_role(user, "reviewer", "admin")
        else:  # kind == "source": trusted regulation source (OD-10)
            if user["role"] == "admin" or (user["role"] == "reviewer" and user.get("trusted_curator", True)):
                return
            fail(403, "FORBIDDEN", "Tài khoản nhà tuyển dụng tự đăng ký không có quyền xuất bản tài liệu quy chế nguồn.")

    def insert_document(body, user):
        _check_doc_permission(body.kind, user)
        text = body.text.replace("\r\n", "\n").replace("\r", "\n")
        with connect(database_path) as db:
            cursor = db.execute("INSERT INTO documents(owner_id,kind,title,text) VALUES(?,?,?,?)",
                                (user["id"], body.kind, body.title, text))
            return document(db, cursor.lastrowid, user)

    @api.post("/api/v1/documents", response_model=DocumentOut, status_code=201, tags=["Documents"])
    def add_document(body: DocumentInput, user: User):
        return insert_document(body, user)

    @api.post("/api/v1/documents/import", response_model=DocumentOut, status_code=201, tags=["Documents"])
    def import_pdf(user: User, kind: Annotated[Literal["cv", "jd", "source"], Form()],
                   title: Annotated[str, Form(min_length=1, max_length=200)], file: Annotated[UploadFile, File()]):
        _check_doc_permission(kind, user)
        text = extract_pdf_text(file)
        return insert_document(DocumentInput(kind=kind, title=title, text=text), user)

    @api.get("/api/v1/documents", response_model=DocumentList, tags=["Documents"])
    def list_documents(user: User, kind: Literal["cv", "jd", "source"] | None = None,
                       limit: Limit = 20, offset: Offset = 0):
        where = "(kind!='cv' OR owner_id=?)"
        args = [user["id"]]
        if kind:
            where += " AND kind=?"
            args.append(kind)
        with connect(database_path) as db:
            total = db.execute("SELECT COUNT(*) FROM documents WHERE " + where, args).fetchone()[0]
            rows = db.execute("SELECT * FROM documents WHERE " + where + " ORDER BY id LIMIT ? OFFSET ?",
                              [*args, limit, offset]).fetchall()
        return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    @api.get("/api/v1/documents/{document_id}", response_model=DocumentOut, tags=["Documents"])
    def get_document(document_id: int, user: User):
        with connect(database_path) as db:
            return document(db, document_id, user)

    @api.post("/api/v1/confirmations", response_model=ConfirmationOut, status_code=201, tags=["Applications"])
    def confirm(body: Pair, user: User):
        """Chuẩn bị tham số cho người dùng xem; chưa tạo ứng tuyển. Xác nhận có hiệu lực 300 giây."""
        return prepare_confirmation(database_path, body, user, clock())

    @api.post("/api/v1/applications", response_model=ApplicationOut, status_code=201, tags=["Applications"])
    def apply(body: ApplicationInput, user: User):
        """Chỉ ứng tuyển mô phỏng; mã xác nhận dùng một lần. Gửi lại sau thành công trả 409."""
        return create_application(database_path, body, user, clock)

    @api.get("/api/v1/applications", response_model=ApplicationList, tags=["Applications"])
    def list_applications(user: User, limit: Limit = 20, offset: Offset = 0):
        with connect(database_path) as db:
            args = (user["id"], user["id"])
            where = "a.user_id=? OR j.owner_id=?"
            query = " FROM applications a JOIN documents j ON j.id=a.jd_id WHERE " + where
            total = db.execute("SELECT COUNT(*)" + query, args).fetchone()[0]
            rows = db.execute("SELECT a.*" + query + " ORDER BY a.id LIMIT ? OFFSET ?", (*args, limit, offset)).fetchall()
        return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    @api.post("/api/v1/tools/execute", response_model=DocumentOut | ApplicationOut | dict, tags=["Tools"])
    def run_tool(body: ToolInput, user: User, request: Request):
        request.state.tool_name = body.name
        if body.name == "create_application_draft":
            args = ApplicationDraftToolInput.model_validate(body.arguments)
            return create_application_draft(database_path, user, clock, args, require_confirmation=True)
        if body.name == "create_application":
            args = ApplicationInput.model_validate(body.arguments)
            return create_application(database_path, args, user, clock)
        args = ReadToolArgs.model_validate(body.arguments)
        with connect(database_path) as db:
            return document(db, args.document_id, user, "cv" if body.name == "get_cv" else "jd")

    def service_result(operation, *args):
        if api.state.ai is None:
            fail(503, "AI_UNAVAILABLE", "B chưa tích hợp AI hoặc dịch vụ không sẵn sàng; không tạo kết quả giả.")
        try:
            return getattr(api.state.ai, operation)(*args)
        except HTTPException:
            raise
        except (TimeoutError, ConnectionError, OSError):
            fail(503, "AI_UNAVAILABLE", "Dịch vụ AI không sẵn sàng hoặc quá thời gian chờ.")
        except Exception:
            fail(502, "INVALID_AI_OUTPUT", "AI trả phản hồi không hợp lệ; không lưu kết quả.")

    @api.post("/api/v1/evaluations", response_model=EvaluationOut, status_code=201, tags=["AI integration"])
    def evaluate(body: Pair, user: User):
        with connect(database_path) as db:
            cv, jd = checked_pair(db, body, user)
        raw = service_result("evaluate", cv, jd)
        try:
            result = EvaluationResult.model_validate(raw)
            for criterion in result.criteria:
                if criterion.label != "insufficient_evidence" and (not criterion.cv_evidence or criterion.cv_evidence not in cv["text"]):
                    raise ValueError("CV evidence is not a quote")
            if result.mode != "local":
                fail(503, "CLOUD_DISABLED", "Bản demo hiện chỉ chấp nhận chế độ cục bộ.")
        except (ValidationError, ValueError, TypeError):
            fail(502, "INVALID_AI_OUTPUT", "Điểm, bằng chứng hoặc siêu dữ liệu AI không hợp lệ.")
        with connect(database_path) as db:
            cursor = db.execute("INSERT INTO evaluations(user_id,cv_id,jd_id,cv_version,jd_version,result_json,created_at) VALUES(?,?,?,?,?,?,?)",
                                (user["id"], body.cv_id, body.jd_id, cv["version"], jd["version"], result.model_dump_json(), clock()))
            return {"id": cursor.lastrowid, "user_id": user["id"], **body.model_dump(),
                    "cv_version": cv["version"], "jd_version": jd["version"], "result": result, "created_at": clock()}

    @api.get("/api/v1/evaluations/{evaluation_id}", response_model=EvaluationOut, tags=["AI integration"])
    def get_evaluation(evaluation_id: int, user: User):
        with connect(database_path) as db:
            row = db.execute("SELECT * FROM evaluations WHERE id=?", (evaluation_id,)).fetchone()
            if row is None:
                fail(404, "NOT_FOUND", "Không tìm thấy kết quả.")
            if row["user_id"] != user["id"]:
                fail(403, "FORBIDDEN", "Không được xem kết quả của người khác.")
            document(db, row["cv_id"], user, "cv")
            document(db, row["jd_id"], user, "jd")
        return {k: row[k] for k in ("id", "user_id", "cv_id", "jd_id", "created_at")} | {
            "cv_version": row["cv_version"], "jd_version": row["jd_version"], "result": json.loads(row["result_json"])}

    @api.post("/api/v1/answers", response_model=AnswerOut, tags=["AI integration"])
    def answer(body: AnswerInput, user: User):
        with connect(database_path) as db:
            sources = [dict(r) for r in db.execute("SELECT * FROM documents WHERE kind IN ('jd','source') ORDER BY id LIMIT 10")]
        raw = service_result("answer", body.question, sources)
        try:
            result = AnswerOut.model_validate(raw)
            for citation in result.citations:
                if not any(source["id"] == citation.document_id and source["version"] == citation.version
                           and citation.quote in source["text"] for source in sources):
                    raise ValueError("Citation not in permitted source")
            if result.mode != "local":
                fail(503, "CLOUD_DISABLED", "Bản demo hiện chỉ chấp nhận chế độ cục bộ.")
            return result
        except (ValidationError, ValueError, TypeError):
            fail(502, "INVALID_AI_OUTPUT", "Trích dẫn hoặc định dạng trả lời không hợp lệ.")

    @api.get("/api/v1/audit-events", response_model=AuditList, tags=["Audit"])
    def audit_events(user: User, limit: Limit = 20, offset: Offset = 0):
        require_role(user, "admin")
        with connect(database_path) as db:
            total = db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
            rows = db.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
        return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}

    @api.get("/api/v1/metrics", response_model=MetricsOut, tags=["Audit"])
    def metrics(user: User):
        require_role(user, "admin")
        with connect(database_path) as db:
            row = db.execute("SELECT SUM(kind='cv') AS cv_count,SUM(kind='jd') AS jd_count FROM documents").fetchone()
            count = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
            has_job_apps = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='job_applications'"
            ).fetchone()
            if has_job_apps:
                count += db.execute("SELECT COUNT(*) FROM job_applications").fetchone()[0]
        return {"cv_count": row["cv_count"] or 0, "jd_count": row["jd_count"] or 0,
                "application_count": count, "unit": "records"}

    @api.get("/api/v1/admin/overview", tags=["Audit"])
    def admin_overview(user: User):
        require_role(user, "admin")
        users_by_role = {"student": 0, "reviewer": 0, "admin": 0}
        jobs_by_state = {
            "pending_screening": 0, "held_for_review": 0, "pending_approval": 0,
            "needs_info": 0, "approved": 0, "rejected": 0,
        }
        applications_by_status = {"submitted": 0, "reviewing": 0, "shortlisted": 0, "rejected": 0}
        with connect(database_path) as db:
            ensure_job_applications_table(db)
            for row in db.execute("SELECT role, COUNT(*) AS c FROM users GROUP BY role"):
                users_by_role[row["role"]] = row["c"]
            for row in db.execute("SELECT state, COUNT(*) AS c FROM job_versions GROUP BY state"):
                jobs_by_state[row["state"]] = row["c"]
            for row in db.execute("SELECT status, COUNT(*) AS c FROM job_applications WHERE superseded=0 GROUP BY status"):
                applications_by_status[row["status"]] = row["c"]
            docs = {r["kind"]: r["c"] for r in db.execute("SELECT kind, COUNT(*) AS c FROM documents GROUP BY kind")}
            legacy_apps = db.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
            audit_count = db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
            survey_rounds = db.execute("SELECT COUNT(*) FROM survey_rounds").fetchone()[0]
        return {
            "users_by_role": users_by_role,
            "jobs_by_state": jobs_by_state,
            "applications_by_status": applications_by_status,
            "cv_count": docs.get("cv", 0),
            "jd_doc_count": docs.get("jd", 0),
            "source_doc_count": docs.get("source", 0),
            "total_applications": sum(applications_by_status.values()) + legacy_apps,
            "audit_count": audit_count,
            "survey_rounds": survey_rounds,
        }

    return api


# Default web server logs must not receive request bodies or bearer credentials.
logging.getLogger("pypdf").setLevel(logging.ERROR)
app = create_app(os.getenv("CSE3051_DATABASE", "var/demo.sqlite3"))
