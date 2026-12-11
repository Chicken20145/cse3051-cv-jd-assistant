import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ck08.m9 import (
    DEFAULT_VI_MODEL,
    M9Pilot,
    M9Vietnamese,
    VI_DEFAULT_THRESHOLD,
    extract_m9_vi_flags,
    load_m9_pilot,
    load_m9_vi,
    vi_review_flags,
)

try:
    import joblib as _joblib  # noqa: F401
    import sklearn as _sklearn  # noqa: F401
    HAS_M9_DEPS = True
except ImportError:
    HAS_M9_DEPS = False

SAMPLE = json.loads((Path(__file__).resolve().parent / "fixtures/b/job_version.json").read_text(encoding="utf-8"))


class M9Test(unittest.TestCase):
    def test_direct_job_json_is_scored_at_exact_threshold(self):
        score = Mock(return_value=0.50)
        pilot = M9Pilot(0.50, score)
        result = pilot.screen({**SAMPLE, "fraudulent": True, "model_path": "untrusted.joblib"})

        score.assert_called_once_with(("thực tập lập trình backend", "hỗ trợ phát triển và kiểm thử api.",
                                       "biết python và sql."))
        self.assertEqual((result["job_id"], result["version"]), ("JD001", 1))
        self.assertEqual((result["status"], result["mode"]), ("ok", "emscad_pilot"))
        self.assertEqual((result["risk_score"], result["threshold"]), (0.50, 0.50))
        self.assertEqual(result["decision"], "hold_for_review")

    def test_missing_requirements_and_no_inference_side_effects(self):
        score = Mock(return_value=0.4999999)
        result = M9Pilot(0.50, score).screen({**SAMPLE, "requirements": None,
                                             "description": "<p> Apply at https://example.com. </p>"})
        score.assert_called_once_with(("thực tập lập trình backend", "apply at contacttoken", ""))
        self.assertEqual(result["decision"], "pass_screening")

    def test_invalid_json_inputs_are_rejected_before_scoring(self):
        score = Mock()
        pilot = M9Pilot(0.50, score)
        for fields in ({"job_id": ""}, {"version": True}, {"version": 0}, {"title": 123},
                       {"description": " "}, {"requirements": []}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                pilot.screen({**SAMPLE, **fields})
        score.assert_not_called()

    def test_score_failure_and_invalid_score_remain_pending(self):
        for score in (Mock(side_effect=ValueError("provider failure")), Mock(return_value=float("nan"))):
            with self.subTest(score=score):
                result = M9Pilot(0.50, score).screen(SAMPLE)
                self.assertEqual(result["status"], "screening_unavailable")
                self.assertEqual(result["decision"], "pending_screening")
                self.assertIsNone(result["risk_score"])

    def test_artifact_pin_rejects_untrusted_data_before_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            untrusted = Path(tmp) / "model.joblib"
            untrusted.write_bytes(b"not the trained pilot")
            joblib = Mock()
            with patch.dict("sys.modules", {"joblib": joblib}):
                result = load_m9_pilot(untrusted, threshold=0.50).screen(SAMPLE)
            joblib.load.assert_not_called()
        self.assertEqual(result["decision"], "pending_screening")

    def test_structured_flags_leave_model_score_and_decision_unchanged(self):
        score = Mock(return_value=0.30)
        job = {**SAMPLE, "fee": {"status": "unknown", "amount": 500000},
               "salary": {"status": "specified", "min_amount": 2000000, "max_amount": 10000000,
                          "currency": "VND", "period": None}}
        result = M9Pilot(0.50, score).screen(job)
        score.assert_called_once_with(("thực tập lập trình backend", "hỗ trợ phát triển và kiểm thử api.",
                                       "biết python và sql."))
        self.assertEqual((result["risk_score"], result["decision"]), (0.30, "pass_screening"))
        self.assertEqual({flag["code"] for flag in result["review_flags"]},
                         {"positive_candidate_fee", "wide_salary_interval"})

    def test_no_flags_for_missing_unsupported_or_nonfinite_pay(self):
        invalid = [
            {"fee": {"status": "unknown", "amount": None}},
            {"fee": {"amount": True}},
            {"fee": {"amount": float("inf")}},
            {"salary": {"status": "not_stated", "currency": "VND", "min_amount": 1, "max_amount": 100}},
            {"salary": {"status": "specified", "currency": "USD", "min_amount": 1, "max_amount": 100}},
            {"salary": {"status": "specified", "currency": "VND", "min_amount": 0, "max_amount": 100}},
            {"salary": {"status": "specified", "currency": "VND", "min_amount": 10, "max_amount": 49}},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                result = M9Pilot(0.50).screen({**SAMPLE, **fields})
                self.assertEqual(result["decision"], "pending_screening")
                self.assertEqual(result["review_flags"], [])

    def test_flags_survive_inference_failure(self):
        score = Mock(side_effect=ValueError("unavailable"))
        result = M9Pilot(0.50, score).screen({**SAMPLE, "fee": {"amount": 100000}})
        self.assertEqual((result["decision"], result["risk_score"]), ("pending_screening", None))
        self.assertEqual(result["review_flags"], [
            {"code": "positive_candidate_fee", "field": "fee.amount", "evidence": {"amount": 100000}},
        ])


class M9VietnameseTest(unittest.TestCase):
    def test_extract_flags_and_explainable_contradictions(self):
        job = {
            **SAMPLE,
            "title": "Thực Tập Sinh Tuyển Dụng Parttime",
            "salary_text": "1–2 triệu đồng/tháng",
            "allowance": "Hỗ trợ data kinh doanh BĐS đất nền",
            "requirements": "Sinh viên đáp ứng thực tập không lương",
            "contact_channel": "Đăng ký qua Zalo phòng đào tạo",
            "fee_declared": "Có",
            "description": "Làm theo ca 06h–14h, 6 ngày/tuần.",
        }
        flags = extract_m9_vi_flags(job)
        self.assertEqual(flags, {
            "flag_fee_declared": "yes",
            "flag_informal_channel": "informal",
            "flag_salary_mismatch": "yes",
            "flag_schedule_or_role_mismatch": "yes",
        })
        codes = {f["code"] for f in vi_review_flags(job)}
        self.assertEqual(codes, {
            "declared_candidate_fee",
            "informal_contact_channel",
            "salary_unpaid_or_wide_mismatch",
            "schedule_or_role_mismatch",
        })

    def test_screen_threshold_and_fail_closed(self):
        scorer = Mock(return_value=0.35)
        model = M9Vietnamese(0.35, scorer)
        res = model.screen({**SAMPLE, "contact_channel": "Nộp qua Vieclam24h"})
        self.assertEqual((res["status"], res["mode"], res["decision"]), ("ok", "ck08_vi_v2", "hold_for_review"))
        args = scorer.call_args.args[0]
        self.assertEqual(args[1:], ["no", "portal"])

        failing = M9Vietnamese(0.35, Mock(side_effect=RuntimeError("boom"))).screen(
            {**SAMPLE, "contact_channel": "Liên hệ Zalo"}
        )
        self.assertEqual((failing["status"], failing["decision"], failing["risk_score"]), ("screening_unavailable", "pending_screening", None))
        self.assertEqual(failing["review_flags"][0]["code"], "informal_contact_channel")

    def test_load_m9_vi_rejects_untrusted_sha256_before_deserializing(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "fake_vi.joblib"
            bad.write_bytes(b"corrupted checkpoint")
            joblib_mock = Mock()
            with patch.dict("sys.modules", {"joblib": joblib_mock}):
                res = load_m9_vi(bad, threshold=0.33).screen(SAMPLE)
            joblib_mock.load.assert_not_called()
        self.assertEqual(res["decision"], "pending_screening")
        self.assertEqual(res["threshold"], 0.33)

    @unittest.skipUnless(HAS_M9_DEPS and DEFAULT_VI_MODEL.exists(), "sklearn/joblib venv or checkpoint unavailable")
    def test_live_m9_vi_checkpoint_screens_legit_and_scam(self):
        model = load_m9_vi()
        legit = model.screen({
            "job_id": "TEST-LEGIT-1", "version": 1,
            "title": "Thực Tập Sinh Phân Tích Dữ Liệu",
            "description": "Hỗ trợ làm sạch dữ liệu và vẽ biểu đồ báo cáo tuần cùng team BI.",
            "requirements": "Sinh viên năm 3–4 ngành CNTT hoặc Thống kê, biết SQL cơ bản.",
            "salary": "4–5 triệu đồng/tháng",
            "allowance": "Hỗ trợ gửi xe và dấu mộc thực tập",
            "location": "Quận 1, TP.HCM",
            "employer": "Công ty Cổ phần Công nghệ Minh Bạch",
            "contact_channel": "Nộp hồ sơ trực tuyến qua Vieclam24h",
            "fee_declared": "Không",
            "fee_detail": "Không thu bất kỳ khoản phí nào",
        })
        scam = model.screen({
            "job_id": "TEST-SCAM-1", "version": 1,
            "title": "Thực Tập Sinh Kế Toán (Bao Đậu Dấu Mộc)",
            "description": "Hướng dẫn đóng dấu xác nhận thực tập, nộp hồ sơ nhanh nhận việc ngay.",
            "requirements": "Sinh viên năm cuối không cần kinh nghiệm.",
            "salary": "Không nêu",
            "allowance": "Không nêu",
            "location": "Làm việc online toàn quốc",
            "employer": "Trung tâm Đào tạo Nghề A",
            "contact_channel": "Đăng ký qua Zalo phòng đào tạo",
            "fee_declared": "Có",
            "fee_detail": "Phí hướng dẫn số liệu và đóng dấu xác nhận 1.800.000 đồng",
        })
        self.assertEqual(legit["status"], "ok")
        self.assertEqual(scam["status"], "ok")
        self.assertEqual(legit["threshold"], VI_DEFAULT_THRESHOLD)
        self.assertLess(legit["risk_score"], scam["risk_score"])
        self.assertEqual(scam["decision"], "hold_for_review")
