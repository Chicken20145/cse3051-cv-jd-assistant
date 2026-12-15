"""Integration tests verifying Role B M9 Vietnamese screener and M7 RAG v2 in Role A."""
import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.local_ai import LocalOllamaAI
from app.main import create_app
from app.run import _load_m9
from conftest import auth

M9_VI_PATH = Path(r"C:\QuanNewData\Train AI\evidence\local\m9-opt-20261210\m9_vi_v2_remake.joblib")


def _ollama_reply(content: dict) -> dict:
    return {"done_reason": "stop", "message": {"content": json.dumps(content, ensure_ascii=False)}}


def test_load_m9_vi_and_screen_jobs_in_portal(env):
    if not M9_VI_PATH.is_file():
        return
    screener = _load_m9(str(M9_VI_PATH))
    assert screener is not None and screener._score is not None

    _, tokens, path, now = env
    expires = datetime.fromtimestamp(now[0] + 30 * 86400, timezone.utc).isoformat()
    legit = {
        "title": "Thực tập sinh Python Backend",
        "employer": "Công ty Phần mềm ABC",
        "job_type": "internship",
        "description": "Hỗ trợ phát triển REST API cùng mentor kỹ thuật.",
        "requirements": "Biết Python, FastAPI, SQL cơ bản.",
        "location": "Hà Nội",
        "work_mode": "onsite",
        "expires_at": expires,
        "apply_channel": "internal",
        "fee": {"status": "no", "amount": None, "note": None},
        "salary": {"status": "specified", "min_amount": 3_000_000, "max_amount": 5_000_000, "currency": "VND", "period": "month"},
        "allowance": {"status": "not_stated"},
        "experience": {"status": "not_required"},
    }
    scam = {
        "title": "Tuyển CTV nhập liệu tại nhà lương cao",
        "employer": "Nhóm Tuyển Dụng Nhanh",
        "job_type": "parttime",
        "description": "Việc nhẹ tại nhà thu nhập 15-30 triệu/tháng, nhận việc ngay không cần phỏng vấn.",
        "requirements": "Đóng trước 500k phí đồng phục và kích hoạt tài khoản, liên hệ Zalo gấp.",
        "location": "Toàn quốc",
        "work_mode": "remote",
        "expires_at": expires,
        "apply_channel": "Zalo 0912345678",
        "fee": {"status": "yes", "amount": 500_000, "note": "Thu 500k cọc đồng phục và thẻ nhân viên"},
        "salary": {"status": "specified", "min_amount": 15_000_000, "max_amount": 30_000_000, "currency": "VND", "period": "month"},
        "allowance": {"status": "not_stated"},
        "experience": {"status": "not_required"},
    }

    with TestClient(
        create_app(
            path,
            clock=lambda: now[0],
            screening=screener.screen,
            screening_threshold=screener.threshold,
        )
    ) as client:
        r_legit = client.post("/api/v1/job-versions/legit-py-01", json=legit, headers=auth(tokens, "reviewer"))
        assert r_legit.status_code == 201
        assert r_legit.json()["state"] == "pending_approval"

        r_scam = client.post("/api/v1/job-versions/scam-zalo-01", json=scam, headers=auth(tokens, "reviewer"))
        assert r_scam.status_code == 201
        assert r_scam.json()["state"] == "held_for_review"

        admin_list = client.get("/api/v1/job-versions?state=held_for_review", headers=auth(tokens, "admin")).json()
        held = [item for item in admin_list["items"] if item["job_id"] == "scam-zalo-01"]
        assert len(held) == 1
        pts = held[0]["screening"]["signal_points"]
        assert pts.get("positive_candidate_fee") == 35
        assert pts.get("informal_contact_channel") == 30


def test_local_ai_rag_v2_multi_citation_verify_and_cv_guard(monkeypatch):
    ai = LocalOllamaAI(chat_model="qwen3.5:9b", rag_threshold=0.1)
    monkeypatch.setattr("app.local_ai.embedding_vectors", lambda texts: ([[1.0, 0.0]] * len(texts), len(texts)))

    sources = [
        {"id": 1, "version": 1, "kind": "cv", "title": "CV mật", "text": "Mật mã CV nội bộ: SECRET_9911."},
        {"id": 2, "version": 1, "kind": "source", "title": "Quy chế A", "text": "Hồ sơ thực tập nộp định dạng PDF."},
        {"id": 3, "version": 2, "kind": "source", "title": "Quy chế B", "text": "Thời lượng thực tập tối thiểu 8 tuần."},
    ]

    replies = iter([
        {"answerable": True, "evidence_ids": [1, 2], "answer": "Nộp PDF và thời lượng tối thiểu 8 tuần."},
        {"supported": True, "missing_info": False},
    ])
    seen_payloads = []

    def fake_ollama(payload):
        seen_payloads.append(payload)
        return _ollama_reply(next(replies))

    monkeypatch.setattr("app.local_ai.call_ollama", fake_ollama)
    ans = ai.answer("Nộp file gì và mấy tuần?", sources)
    assert ans["abstained"] is False
    assert [c["document_id"] for c in ans["citations"]] == [2, 3]
    assert "SECRET_9911" not in seen_payloads[0]["messages"][1]["content"]

    only_cv = ai.answer("SECRET_9911 là gì?", [sources[0]])
    assert only_cv["abstained"] is True and only_cv["citations"] == []

    replies_fail = iter([
        {"answerable": True, "evidence_ids": [1], "answer": "Hạn cuối là 30/12."},
        {"supported": True, "missing_info": True},
    ])
    monkeypatch.setattr("app.local_ai.call_ollama", lambda _: _ollama_reply(next(replies_fail)))
    abstained = ai.answer("Hạn cuối là ngày nào?", sources[1:])
    assert abstained["abstained"] is True and abstained["citations"] == []


def test_fe_ui_demo_qa_fixes_and_contracts(env):
    client, _, _, _ = env
    portal_js = client.get("/static/portal.js").text
    admin_js = client.get("/static/admin.js").text
    reviewer_js = client.get("/static/reviewer.js").text
    css = client.get("/static/portal.css").text

    assert 'navigateTo("viec-lam");' in portal_js
    assert '$("apps-grid").hidden = role === "admin" || role === "reviewer";' in portal_js
    assert 'pay.period === "hour" ? "/giờ"' in portal_js
    assert 'parttime: "Bán thời gian"' in portal_js
    assert "Ngoài phạm vi / Chưa đủ căn cứ" in portal_js
    assert "Đang tra cứu tài liệu và kiểm chứng câu trả lời" in portal_js
    assert "SIGNAL_LABELS" in admin_js
    assert "Mã đợt khảo sát" in admin_js
    assert ".badge.info" in css and "white-space: nowrap; flex-shrink: 0;" in css
    for txt in (portal_js, admin_js, reviewer_js):
        for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "localStorage", "sessionStorage"):
            assert forbidden not in txt

