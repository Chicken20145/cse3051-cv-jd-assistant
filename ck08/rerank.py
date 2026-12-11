"""Optional local LoRA inference, separate from B's unreleased Qwen strict policy."""
import hashlib
import json
import math
from pathlib import Path

from .recommend import PROFILE_FIELDS, allowed_fields, recommend_many
from . import recommend as engine


class RerankingUnavailable(RuntimeError):
    """The configured local reranker could not complete inference."""


def load_lora_scorer(adapter_dir, base_model_dir):
    """Load only operator-provisioned local weights; never download or execute remote code."""
    adapter = Path(adapter_dir).resolve()
    manifest = json.loads((Path(__file__).with_name("b_artifacts.json")).read_text(encoding="utf-8"))
    for name, digest in manifest["lora"]["files"].items():
        if hashlib.sha256((adapter / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unverified LoRA artifact: {name}")
    config = json.loads((adapter / "adapter_config.json").read_text(encoding="utf-8"))
    if config["base_model_name_or_path"] != "BAAI/bge-reranker-v2-m3" or config["task_type"] != "SEQ_CLS":
        raise ValueError("Unsupported adapter base or task")
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from peft import PeftModel
    tokenizer = AutoTokenizer.from_pretrained(str(adapter), local_files_only=True, trust_remote_code=False)
    base = AutoModelForSequenceClassification.from_pretrained(
        str(Path(base_model_dir).resolve()), local_files_only=True, trust_remote_code=False, use_safetensors=True)
    model = PeftModel.from_pretrained(base, str(adapter), local_files_only=True, is_trainable=False).eval()
    def score_pairs(pairs):
        values = []
        with torch.inference_mode():
            for offset in range(0, len(pairs), 4):
                batch = tokenizer(pairs[offset:offset + 4], padding=True, truncation=True,
                                  max_length=512, return_tensors="pt")
                logits = model(**batch).logits
                if logits.ndim != 2 or logits.shape[1] != 1:
                    raise ValueError("Reranker must return one logit per pair")
                values.extend(torch.sigmoid(logits[:, 0]).tolist())
        return values
    return score_pairs


def rerank_recommendations(profile, jobs, as_of, *, min_similarity, score_pairs, candidate_count=30):
    report = recommend_many([profile], jobs, as_of, min_similarity=min_similarity, ranking_only=True)[0]
    if report["status"] != "ok":
        return report
    candidates = report["results"][:candidate_count]
    catalog = {(j["job_id"], j["version"]): j for j in jobs}
    safe_profile = allowed_fields(profile, PROFILE_FIELDS)
    query = json.dumps(safe_profile, ensure_ascii=False)
    pairs = [(query, json.dumps({"title": r["title"], "requirements": catalog[(r["job_id"], r["version"])].get("requirements", "")}, ensure_ascii=False)) for r in candidates]
    try:
        scores = score_pairs(pairs)
    except (RuntimeError, OSError) as exc:
        raise RerankingUnavailable("Local reranker unavailable") from exc
    if (len(scores) != len(candidates) or any(type(s) not in (int, float) or not math.isfinite(s) or not 0 <= s <= 1 for s in scores)):
        raise ValueError("Invalid LoRA scores")
    ordered = sorted(zip(scores, candidates, strict=True), key=lambda pair: (-pair[0], -pair[1]["similarity"], pair[1]["job_id"]))
    report["results"] = [{**r, "rank": i, "similarity": round(r["similarity"], 6),
                          **engine.explain(safe_profile, {"requirements": catalog[(r["job_id"], r["version"])].get("requirements", "")})}
                         for i, (_, r) in enumerate(ordered[:5], 1)]
    return report
