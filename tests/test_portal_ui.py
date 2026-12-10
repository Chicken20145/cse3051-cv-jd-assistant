"""TDD contract tests for redesigned CK08 student job portal UI and static assets."""
from html.parser import HTMLParser
import re

from fastapi.testclient import TestClient

from conftest import auth


class _TagIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.by_id = [], {}

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        self.stack.append((tag, attr_map.get("id")))
        if "id" in attr_map:
            self.by_id[attr_map["id"]] = (tag, attr_map, [sid for _, sid in self.stack[:-1] if sid])

    def handle_endtag(self, tag):
        while self.stack:
            top, _ = self.stack.pop()
            if top == tag:
                break


def test_portal_accessibility_css_and_rec_details_contract(env):
    c, _, _, _ = env
    parser = _TagIndex()
    parser.feed(c.get("/").text)
    main_tag, main_attrs, _ = parser.by_id["main-content"]
    assert main_tag == "main" and main_attrs.get("tabindex") == "-1"
    err_tag, err_attrs, err_ancestors = parser.by_id["auth-error"]
    assert "auth-dialog" in err_ancestors and err_attrs.get("role") == "alert" and "hidden" in err_attrs

    css = c.get("/static/portal.css").text
    assert not re.search(r"html\s*\{[^}]*overflow-x\s*:\s*clip", css)
    assert not re.search(r"border-left\s*:\s*[2-9]\d*px", css)

    js = c.get("/static/portal.js").text
    assert "beforeunload" in js and "isEditorDirty()" in js
    assert "Tin tuyển dụng này hiện không còn trong danh mục đã duyệt hoặc đã hết hạn." in js
    assert 'addEventListener("toggle"' in js and "/jobs?limit=" in js

    for home_id in ("home-profile-summary", "goto-profile", "rec-result"):
        assert "view-viec-lam" in parser.by_id[home_id][2], f"{home_id} must be inside #view-viec-lam"
    for profile_id in ("upload-form", "profile-summary", "live-rec-form", "edit-cv-form", "replace-pdf-form"):
        ancestors = parser.by_id[profile_id][2]
        assert "view-ho-so" in ancestors and "view-viec-lam" not in ancestors, f"{profile_id} must be in #view-ho-so only"
    assert ".home-grid" in css and "profileOverrides" in js
    html_text = c.get("/").text
    for removed in ("demo-bar", "rec-scenario", "load-rec", "Xem mẫu", "Tình huống mẫu", "dữ liệu mô phỏng", "Bản thử nghiệm", "ứng tuyển thử", "thử nghiệm"):
        assert removed not in html_text and removed not in js
    assert "hồ sơ chuyên môn đã đọc" not in html_text.casefold()


def test_portal_static_assets_and_shell_contract(env):
    c, _, _, _ = env
    html_res = c.get("/")
    assert html_res.status_code == 200 and "text/html" in html_res.headers["content-type"]
    html = html_res.text
    for expected in (
        "Hồ sơ &amp; Việc làm", "Việc làm phù hợp", "Thông tin của bạn", 'href="/static/portal.css"',
        'src="/static/portal.js"', 'href="#viec-lam"', 'href="#ho-so"', 'href="#hoi-dap"',
        'href="#don-ung-tuyen"', 'id="auth-dialog"', 'id="upload-form"', 'id="profile-summary"',
        'id="catalog-list"', 'class="skip-link"',
    ):
        assert expected in html, f"Missing in index.html: {expected}"

    css_res = c.get("/static/portal.css")
    assert css_res.status_code == 200 and "text/css" in css_res.headers["content-type"]
    css = css_res.text
    assert "[hidden]" in css and "display: none !important" in css
    assert "prefers-reduced-motion" in css and ":focus-visible" in css and "44px" in css

    js_res = c.get("/static/portal.js")
    assert js_res.status_code == 200 and "javascript" in js_res.headers["content-type"]
    js = js_res.text
    for api_hook in (
        "/jobs", "/profiles/from-cv", "/recommendations", "/cvs/", "/replace",
        "VERSION_CONFLICT", "Chưa nêu mức lương", "AbortController",
        "sessionGen", "selGen", "điền thông tin từ CV",
    ):
        assert api_hook in js, f"Missing in portal.js: {api_hook}"
    for stale_copy in ("trích thông tin chuyên môn", "đối chiếu trích đoạn cục bộ"):
        assert stale_copy not in html and stale_copy not in js
    for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "eval(", "localStorage", "sessionStorage"):
        assert forbidden not in html and forbidden not in js


def test_portal_no_fake_mapping_or_inline_script_injection(env):
    c, _, _, _ = env
    html = c.get("/").text
    assert "<script>" not in html and "javascript:" not in html
    assert 'id="confirmation"' in html and 'id="rec-scenario"' not in html


def test_portal_upload_analyze_recommend_update_bootstrap_workflow(env, monkeypatch):
    from app.main import create_app

    _, tokens, path, now = env

    def mock_rec(profile, jobs, as_of, *, min_similarity):
        assert profile["skills"] == "Python, FastAPI" and profile["major"] == "CNTT"
        return {
            "status": "ok", "embedding_model": "bge-m3:latest", "explanation_model": "qwen3.5:9b",
            "results": [{
                "job_id": "backend-open", "version": 1, "title": "Thực tập Backend",
                "employer": "Doanh nghiệp mẫu", "rank": 1, "similarity": 0.82,
                "explanation_status": "grounded",
                "reason": 'Hồ sơ ghi "Python, FastAPI". Tin tuyển dụng ghi "Biết Python, FastAPI, SQL.".',
                "evidence": {
                    "profile": {"field": "skills", "excerpt": "Python, FastAPI"},
                    "job": {"field": "requirements", "excerpt": "Biết Python, FastAPI, SQL."},
                },
            }],
        }

    with TestClient(create_app(path, clock=lambda: now[0], recommender=mock_rec)) as client:
        cv = client.post("/api/v1/documents", headers=auth(tokens), json={
            "kind": "cv", "title": "CV Portal", "text": "Kỹ năng: Python, FastAPI\nNgành học: CNTT",
        }).json()
        prof = client.post("/api/v1/profiles/from-cv", headers=auth(tokens), json={"cv_id": cv["id"]}).json()
        assert prof["status"] == "ready" and prof["method"] == "sections"
        rec = client.post("/api/v1/recommendations", headers=auth(tokens), json=prof["profile"]).json()
        assert rec["status"] == "ok" and rec["results"][0]["job_id"] == "backend-open"

        upd = client.put(f"/api/v1/cvs/{cv['id']}", headers=auth(tokens), json={
            "title": "CV Portal v2", "text": "Kỹ năng: Python, FastAPI\nNgành học: CNTT", "expected_version": 1,
        }).json()
        assert upd["version"] == 2
        prof2 = client.post("/api/v1/profiles/from-cv", headers=auth(tokens), json={"cv_id": cv["id"]}).json()
        assert prof2["cv_version"] == 2 and prof2["status"] == "ready"
        catalog = client.get("/api/v1/jobs?limit=20&offset=0", headers=auth(tokens)).json()
        assert catalog["total"] == 2 and catalog["items"][0]["job_id"] == "backend-open"
