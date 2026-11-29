import io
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
from pydantic import ValidationError
from pypdf import PdfReader
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.ck08_jobs import register_job_versions
from app.ck08_recommendations import register_recommendations
from app.db import connect, initialize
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
               recommender=recommend_local, recommendation_threshold=0.70,
               screening=None, screening_threshold=None):
    initialize(database_path)
    api = FastAPI(title="CSE3051 — CV/JD API (phần A)", version="0.1.0",
                  description="Chỉ dữ liệu tổng hợp. Ghi ứng tuyển là mô phỏng và cần xác nhận.",
                  responses={code: {"model": ErrorOut} for code in (401, 403, 404, 409, 413, 415, 422, 500, 502, 503)})
    api.state.ai = ai
    api.state.database_path = str(database_path)
    api.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
                       allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
    bearer = HTTPBearer(auto_error=False)

    def current_user(request: Request,
                     credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        user = authenticate(database_path, credential, clock())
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

    @api.get("/", include_in_schema=False)
    def home():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @api.get("/api/v1/me", response_model=UserOut, tags=["Identity"])
    def me(user: User):
        return user

    register_recommendations(api, database_path, User, clock, recommender, recommendation_threshold)
    register_job_versions(api, database_path, User, clock, screening, screening_threshold)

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

    def insert_document(body, user):
        require_role(user, "student" if body.kind == "cv" else "reviewer")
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
        require_role(user, "student" if kind == "cv" else "reviewer")
        if not (file.filename or "").lower().endswith(".pdf"):
            fail(415, "UNSUPPORTED_FILE", "Chỉ hỗ trợ PDF có lớp chữ; văn bản nhập bằng JSON.")
        content = file.file.read(2 * 1024 * 1024 + 1)
        if len(content) > 2 * 1024 * 1024:
            fail(413, "PDF_TOO_LARGE", "PDF vượt giới hạn 2 MiB.")
        if not content.startswith(b"%PDF-"):
            fail(422, "INVALID_PDF", "PDF rỗng hoặc sai định dạng.")
        try:
            reader = PdfReader(io.BytesIO(content), strict=True)
            if reader.is_encrypted or len(reader.pages) > 30:
                fail(422, "UNSUPPORTED_PDF", "Không hỗ trợ PDF mã hóa hoặc quá 30 trang.")
            texts = []
            for page in reader.pages:
                texts.append(page.extract_text() or "")
                if sum(map(len, texts)) > 20000:
                    fail(422, "TEXT_TOO_LONG", "Nội dung vượt giới hạn 20.000 ký tự.")
            text = "\n".join(texts).strip()
        except HTTPException:
            raise
        except Exception:
            fail(422, "INVALID_PDF", "Không đọc được cấu trúc PDF.")
        if not text:
            fail(422, "PDF_NO_TEXT", "PDF không có lớp chữ; chưa hỗ trợ OCR.")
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

    @api.post("/api/v1/tools/execute", response_model=DocumentOut | ApplicationOut, tags=["Tools"])
    def run_tool(body: ToolInput, user: User, request: Request):
        request.state.tool_name = body.name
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
        return {"cv_count": row["cv_count"] or 0, "jd_count": row["jd_count"] or 0,
                "application_count": count, "unit": "records"}

    return api


# Default web server logs must not receive request bodies or bearer credentials.
logging.getLogger("pypdf").setLevel(logging.ERROR)
app = create_app(os.getenv("CSE3051_DATABASE", "var/demo.sqlite3"))
