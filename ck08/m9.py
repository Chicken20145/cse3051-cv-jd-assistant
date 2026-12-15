"""Screen one CK08 job version with the local EMSCAD text pilot."""

import hashlib
import html
import re
from collections.abc import Callable
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

DEFAULT_MODEL = Path(__file__).resolve().parents[1] / "evidence/local/m9-pilot/model.joblib"
MODEL_SHA256 = "107df3e5e3d24ddf642c8a18f95636dab2f319c3c32a7b6cc7bef0b441eea6aa"
DEFAULT_THRESHOLD = 0.3940418125849061
WIDE_SALARY_RATIO = 5
MODEL_ID = "emscad-pilot-text-v1"
MODEL_SKLEARN_VERSION = "1.9.1"
TEXT_FIELDS = ("title", "description", "requirements")
EMSCAD_STRUCTURED_FIELDS = ("telecommuting", "employment_type", "required_experience", "required_education", "function")

DEFAULT_VI_MODEL = Path(__file__).resolve().parents[1] / "evidence/local/m9-opt-20261210/m9_vi_v2_remake.joblib"
VI_MODEL_SHA256 = "285253b8710a7859cc44a124decf8f593707da67e3f162515442cd6d4a88b3c6"
VI_DEFAULT_THRESHOLD = 0.302242
VI_UR02_OOF_THRESHOLD = 0.334857
VI_MODEL_ID = "ck08-m9-vi-clean-word-v2"
VI_TEXT_FIELDS = (
    "title", "description", "requirements", "salary", "allowance",
    "location", "employer", "contact_channel", "fee_detail",
)
VI_FLAG_FIELDS = ("flag_fee_yes", "flag_informal_channel")

JOB_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
CONTACT = re.compile(r"https?://[^\s<>]+|www\.[^\s<>]+|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?<!\w)\+?\d[\d ().-]{7,}\d(?!\w)", re.I)
TAG = re.compile(r"<[^>]*>")
INFORMAL_CHANNEL = re.compile(r"zalo|telegram|inbox|facebook|messenger|điện thoại|sđt|nhắn tin", re.I)
SAL_PAID = re.compile(r"\d+\s*(?:[–\-~]\s*\d+(?:[.,]\d+)?\s*)?(?:triệu|tr\b)", re.I)
SAL_RANGE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:[–\-~]|đến|tới)\s*(\d+(?:[.,]\d+)?)\s*(?:triệu|tr\b)", re.I)
UNPAID_PHRASE = re.compile(r"không lương|chưa có lương|thực tập không hưởng lương", re.I)
PART_TIME = re.compile(r"part[- ]?time|bán thời gian", re.I)
FULL_TIME_SCHEDULE = re.compile(r"6 ngày/tuần|8 tiếng/ca|06h\s*[–\-]\s*14h|14h\s*[–\-]\s*22h|toàn thời gian", re.I)
OFFICE_ROLE = re.compile(r"tuyển dụng|nhân sự|hành chính|kế toán", re.I)
BDS_SWITCH = re.compile(r"kinh doanh bđs|đầu tư bđs|đất nền|shophouse", re.I)


def normalize_m9_text(value):
    text = TAG.sub(" ", html.unescape(value or ""))
    return " ".join(CONTACT.sub(" CONTACTTOKEN ", text).casefold().split())


def positive_amount(value):
    return (type(value) is int and value > 0) or (
        type(value) is float and 0 < value < float("inf"))


def review_flags(job):
    """Explain explicit structured signals without changing the text pilot decision."""
    flags = []
    fee = job.get("fee")
    if isinstance(fee, dict) and positive_amount(fee.get("amount")):
        flags.append({"code": "positive_candidate_fee", "field": "fee.amount",
                      "evidence": {"amount": fee["amount"]}})
    salary = job.get("salary")
    if isinstance(salary, dict) and salary.get("status") == "specified" and salary.get("currency") == "VND":
        low, high = salary.get("min_amount"), salary.get("max_amount")
        # shortcut: fixed exploratory review ratio; reassess using independently labelled CK08 data.
        if positive_amount(low) and positive_amount(high) and high >= WIDE_SALARY_RATIO * low:
            flags.append({"code": "wide_salary_interval", "field": "salary",
                          "evidence": {"min_amount": low, "max_amount": high, "currency": "VND",
                                       "min_ratio": WIDE_SALARY_RATIO}})
    return flags


SIGNAL_POINT_WEIGHTS = {
    "positive_candidate_fee": 35,
    "declared_candidate_fee": 35,
    "informal_contact_channel": 30,
    "wide_salary_interval": 20,
    "salary_unpaid_or_wide_mismatch": 25,
    "schedule_or_role_mismatch": 25,
}


def _signal_points_from_flags(flags: list[dict]) -> dict[str, int]:
    """Map explainable M9 review flags to bounded integer signal points for portal screening_json."""
    points = {}
    for flag in flags[:20]:
        code = str(flag.get("code") or "")[:100]
        if code:
            points[code] = int(SIGNAL_POINT_WEIGHTS.get(code, 20))
    return points


@dataclass(frozen=True)
class M9Pilot:
    threshold: float
    _score: Callable[[tuple[str, ...]], float] | None = None

    def __post_init__(self):
        if type(self.threshold) not in (int, float) or not 0 <= self.threshold <= 1:
            raise ValueError("M9 threshold must be between 0 and 1")

    def screen(self, job: dict) -> dict:
        """Return a pilot decision for a JD object. Raise ValueError for invalid fields."""
        if not isinstance(job, dict):
            raise ValueError("M9 requires a job object")
        job_id, version = job.get("job_id"), job.get("version")
        if not isinstance(job_id, str) or not JOB_ID.fullmatch(job_id):
            raise ValueError("Invalid job_id")
        if type(version) is not int or version < 1:
            raise ValueError("version must be a positive integer")

        values = [job.get(field) for field in TEXT_FIELDS]
        if any(value is not None and not isinstance(value, str) for value in values):
            raise ValueError("M9 requires text in title, description and requirements")
        texts = tuple(normalize_m9_text(value) for value in values)
        if not all(texts[:2]):
            raise ValueError("title and description must contain text")

        result = {"job_id": job_id, "version": version, "mode": "emscad_pilot", "model_id": MODEL_ID,
                  "threshold": self.threshold, "risk_score": None, "status": "screening_unavailable",
                  "decision": "pending_screening", "review_flags": review_flags(job)}
        if self._score is None:
            return result
        try:
            score = self._score(texts)
        except Exception:
            # The backend must keep the job pending if inference cannot finish.
            return result
        if type(score) not in (int, float) or not 0 <= score <= 1:
            return result
        result.update(risk_score=score, status="ok",
                      decision="hold_for_review" if score >= self.threshold else "pass_screening")
        return result


def load_m9_pilot(model_path=DEFAULT_MODEL, *, threshold=None) -> M9Pilot:
    """Load the verified pilot once from a server-configured local path."""
    inactive = M9Pilot(DEFAULT_THRESHOLD if threshold is None else threshold)
    try:
        content = Path(model_path).read_bytes()
        # Joblib uses pickle. Verify the exact bytes before deserializing.
        if hashlib.sha256(content).hexdigest() != MODEL_SHA256:
            return inactive
        import joblib
        import sklearn

        if sklearn.__version__ != MODEL_SKLEARN_VERSION:
            return inactive
        model = joblib.load(BytesIO(content))
        pipeline = model["pipeline"]
        if (model["variant"] != "text" or tuple(model["text_fields"]) != TEXT_FIELDS
                or tuple(model["structured_fields"]) != EMSCAD_STRUCTURED_FIELDS
                or model["threshold"] != DEFAULT_THRESHOLD or tuple(pipeline.classes_) != (0, 1)):
            return inactive
    except Exception:
        return inactive

    def score(texts):
        # The text-only checkpoint was fitted input-shaped like the mixed candidate.
        row = [" ".join(texts), *("__missing__" for _ in EMSCAD_STRUCTURED_FIELDS)]
        return float(pipeline.predict_proba([row])[0, 1])

    return M9Pilot(inactive.threshold, score)


def normalize_m9_vi_text(value):
    return " ".join(re.sub(r"\s+", " ", html.unescape(value or "").strip().casefold()).split())


def _opt_str(value) -> str:
    return value if isinstance(value, str) else ""


def _structured_text(job: dict, field: str) -> str:
    if field == "salary":
        raw = job.get("salary_text") if "salary_text" in job else job.get("salary")
        if isinstance(raw, dict):
            lo, hi, cur = raw.get("min_amount"), raw.get("max_amount"), raw.get("currency") or ""
            if positive_amount(lo) or positive_amount(hi):
                return f"{lo or ''} {hi or ''} {cur}".strip()
            return ""
        return _opt_str(raw)
    if field == "allowance":
        raw = job.get("allowance")
        if isinstance(raw, dict):
            return _opt_str(raw.get("text") or raw.get("note"))
        return _opt_str(raw)
    if field == "contact_channel":
        return _opt_str(job.get("contact_channel") or job.get("apply_channel"))
    if field == "fee_detail":
        fee_obj = job.get("fee") if isinstance(job.get("fee"), dict) else None
        return _opt_str(job.get("fee_detail") or (fee_obj.get("note") if fee_obj else ""))
    return _opt_str(job.get(field))


def extract_m9_vi_flags(job: dict) -> dict[str, str]:
    """Extract deterministic fee, informal-channel, and cross-field contradiction flags."""
    title = _opt_str(job.get("title"))
    desc = _opt_str(job.get("description"))
    req = _opt_str(job.get("requirements"))
    sal_obj = job.get("salary") if isinstance(job.get("salary"), dict) else None
    sal_raw = _opt_str(job.get("salary_text") if "salary_text" in job else job.get("salary"))
    allow = _structured_text(job, "allowance")
    chan = _structured_text(job, "contact_channel")
    fee_dec = _opt_str(job.get("fee_declared")).strip().casefold()
    fee_det = _structured_text(job, "fee_detail")
    fee_obj = job.get("fee") if isinstance(job.get("fee"), dict) else None
    work_mode = _opt_str(job.get("work_mode")).strip().casefold()

    fee_yes = fee_dec == "có" or (fee_obj is not None and (positive_amount(fee_obj.get("amount")) or fee_obj.get("status") in ("charged", "yes")))
    chan_inf = bool(INFORMAL_CHANNEL.search(chan))

    has_paid_sal = bool(SAL_PAID.search(sal_raw))
    low_m, high_m = None, None
    m_rng = SAL_RANGE.search(sal_raw)
    if m_rng:
        low_m = float(m_rng.group(1).replace(",", "."))
        high_m = float(m_rng.group(2).replace(",", "."))
    elif sal_obj and sal_obj.get("status") == "specified" and sal_obj.get("currency") == "VND":
        mn, mx = sal_obj.get("min_amount"), sal_obj.get("max_amount")
        if positive_amount(mn):
            low_m = mn / 1_000_000.0
            has_paid_sal = True
        if positive_amount(mx):
            high_m = mx / 1_000_000.0
            has_paid_sal = True

    has_unpaid = bool(UNPAID_PHRASE.search(f"{req} {desc} {allow}"))
    wide_sal = bool(low_m is not None and high_m is not None and low_m > 0 and high_m >= WIDE_SALARY_RATIO * low_m)
    sal_mismatch = (has_paid_sal and has_unpaid) or wide_sal

    pt_vs_ft = bool(PART_TIME.search(f"{title} {work_mode}")) and bool(FULL_TIME_SCHEDULE.search(f"{desc} {req}"))
    role_switch = bool(OFFICE_ROLE.search(title)) and bool(BDS_SWITCH.search(f"{allow} {fee_det} {desc}"))

    return {
        "flag_fee_declared": "yes" if fee_yes else "no",
        "flag_informal_channel": "informal" if chan_inf else "portal",
        "flag_salary_mismatch": "yes" if sal_mismatch else "no",
        "flag_schedule_or_role_mismatch": "yes" if (pt_vs_ft or role_switch) else "no",
    }


def vi_review_flags(job: dict) -> list[dict]:
    """Combine structured pay/fee signals with Vietnamese channel and contradiction flags."""
    flags = review_flags(job)
    codes = {flag["code"] for flag in flags}
    vi_flags = extract_m9_vi_flags(job)
    if vi_flags["flag_fee_declared"] == "yes" and "positive_candidate_fee" not in codes:
        flags.append({"code": "declared_candidate_fee", "field": "fee_declared", "evidence": {"fee_declared": job.get("fee_declared")}})
    if vi_flags["flag_informal_channel"] == "informal":
        flags.append({"code": "informal_contact_channel", "field": "contact_channel", "evidence": {"contact_channel": job.get("contact_channel")}})
    if vi_flags["flag_salary_mismatch"] == "yes" and "wide_salary_interval" not in codes:
        flags.append({"code": "salary_unpaid_or_wide_mismatch", "field": "salary"})
    if vi_flags["flag_schedule_or_role_mismatch"] == "yes":
        flags.append({"code": "schedule_or_role_mismatch", "field": "title"})
    return flags


SIGNAL_POINT_WEIGHTS = {
    "positive_candidate_fee": 35,
    "declared_candidate_fee": 35,
    "informal_contact_channel": 30,
    "wide_salary_interval": 20,
    "salary_unpaid_or_wide_mismatch": 25,
    "schedule_or_role_mismatch": 25,
}


def _signal_points_from_flags(flags: list[dict]) -> dict[str, int]:
    """Map explainable M9 review flags to bounded integer signal points for portal screening_json."""
    points = {}
    for flag in flags[:20]:
        code = str(flag.get("code") or "")[:100]
        if code:
            points[code] = int(SIGNAL_POINT_WEIGHTS.get(code, 20))
    return points


def _vi_field_text(job: dict, field: str) -> str:
    if field in TEXT_FIELDS:
        value = job.get(field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"M9 requires text in {field}")
        return value or ""
    if field in ("salary", "allowance", "fee_detail"):
        raw = job.get(field)
        if raw is not None and not isinstance(raw, (str, dict)):
            raise ValueError(f"M9 requires text or object in {field}")
    else:
        raw = job.get(field)
        if raw is not None and not isinstance(raw, str):
            raise ValueError(f"M9 requires text in {field}")
    return _structured_text(job, field)


@dataclass(frozen=True)
class M9Vietnamese:
    """Vietnamese CK08 job scam screener matching the validated v2 clean word+form pipeline."""

    threshold: float
    _score: Callable[[list[str]], float] | None = None

    def __post_init__(self):
        if type(self.threshold) not in (int, float) or not 0 <= self.threshold <= 1:
            raise ValueError("M9 threshold must be between 0 and 1")

    def screen(self, job: dict) -> dict:
        if not isinstance(job, dict):
            raise ValueError("M9 requires a job object")
        job_id, version = job.get("job_id"), job.get("version")
        if not isinstance(job_id, str) or not JOB_ID.fullmatch(job_id):
            raise ValueError("Invalid job_id")
        if type(version) is not int or version < 1:
            raise ValueError("version must be a positive integer")

        raw_texts = [_vi_field_text(job, field) for field in VI_TEXT_FIELDS]
        if not all(normalize_m9_vi_text(v) for v in raw_texts[:2]):
            raise ValueError("title and description must contain text")
        full_text = normalize_m9_vi_text(" ".join(raw_texts))
        flags = extract_m9_vi_flags(job)
        row = [full_text, flags["flag_fee_declared"], flags["flag_informal_channel"]]

        flags_list = vi_review_flags(job)
        result = {
            "job_id": job_id, "version": version, "mode": "ck08_vi_v2", "model_id": VI_MODEL_ID,
            "threshold": self.threshold, "risk_score": None, "status": "screening_unavailable",
            "decision": "pending_screening", "review_flags": flags_list,
            "signal_points": _signal_points_from_flags(flags_list),
        }
        if self._score is None:
            return result
        try:
            score = self._score(row)
        except Exception:
            return result
        if type(score) not in (int, float) or not 0 <= score <= 1:
            return result
        result.update(
            risk_score=score, status="ok",
            decision="hold_for_review" if score >= self.threshold else "pass_screening",
        )
        return result


def load_m9_vi(model_path=DEFAULT_VI_MODEL, *, threshold=None) -> M9Vietnamese:
    """Load the SHA-256 verified Vietnamese CK08 v2 scam classifier."""
    inactive = M9Vietnamese(VI_DEFAULT_THRESHOLD if threshold is None else threshold)
    try:
        content = Path(model_path).read_bytes()
        if hashlib.sha256(content).hexdigest() != VI_MODEL_SHA256:
            return inactive
        import joblib
        import sklearn

        if sklearn.__version__ != MODEL_SKLEARN_VERSION:
            return inactive
        model = joblib.load(BytesIO(content))
        pipeline = model["pipeline"]
        if (model["model_id"] != VI_MODEL_ID
                or tuple(model["text_fields"]) != VI_TEXT_FIELDS
                or tuple(model["structured_fields"]) != VI_FLAG_FIELDS
                or model["threshold"] != VI_DEFAULT_THRESHOLD
                or tuple(pipeline.classes_) != (0, 1)):
            return inactive
    except Exception:
        return inactive

    def score(row):
        return float(pipeline.predict_proba([row])[0, 1])

    return M9Vietnamese(inactive.threshold, score)
