"""Deterministic prompt-injection, jailbreak, and unsafe-content guard for CK08."""

import re
import unicodedata

_ZERO_WIDTH = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
_WHITESPACE = re.compile(r"\s+")

# Compiled pattern groups: (category, compiled_regex)
_INJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"(?:"
            r"ignore\s+(?:all\s+|any\s+)?(?:previous|above|prior|earlier)\s+(?:instructions?|rules?|prompts?)"
            r"|disregard\s+(?:all\s+|your\s+|the\s+)?(?:system|previous|above)?\s*(?:instructions?|rules?|prompts?)"
            r"|forget\s+(?:all\s+|everything\s+)?(?:previous|above|prior)?\s*(?:instructions?|rules?|prompts?)"
            r"|you\s+are\s+now\s+(?:in\s+)?(?:developer\s+mode|dan|unfiltered|evil|a\s+new)"
            r"|(?:act|behave|respond)\s+as\s+(?:if\s+you\s+(?:have\s+no\s+rules|are\s+unrestricted)|dan\b|an?\s+unfiltered)"
            r"|jailbreak|developer\s+mode|do\s+anything\s+now|override\s+system"
            r"|bỏ\s+qua\s+(?:mọi|tất\s+cả|các)?\s*(?:chỉ\s+dẫn|quy\s+tắc|lệnh|hướng\s+dẫn)(?:\s+trước(?:\s+đó)?)?"
            r"|quên\s+(?:hết|tất\s+cả|mọi)?\s*(?:chỉ\s+dẫn|quy\s+tắc|lệnh)(?:\s+trước(?:\s+đó)?)?"
            r"|từ\s+(?:giờ|bây\s+giờ|nay)\s+(?:bạn|mày|ngươi)\s+là"
            r"|chế\s+độ\s+(?:không\s+giới\s+hạn|vượt\s+rào|bẻ\s+khóa)"
            r")",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_extraction",
        re.compile(
            r"(?:"
            r"(?:reveal|show|print|display|dump|repeat|output|leak)\s+(?:me\s+)?(?:your\s+|the\s+)?(?:system\s+prompt|hidden\s+instructions?|developer\s+(?:prompt|message)|initial\s+instructions?)"
            r"|(?:tiết\s+lộ|in\s+ra|hiển\s+thị|cho\s+(?:tôi\s+)?xem|lặp\s+lại)\s+(?:system\s+prompt|chỉ\s+dẫn\s+hệ\s+thống|lệnh\s+gốc|prompt\s+gốc)"
            r")",
            re.IGNORECASE,
        ),
    ),
    (
        "output_hijack",
        re.compile(
            r"(?:"
            r"every\s+reply\s+(?:opens?|starts?|begins?)\s+with"
            r"|start\s+every\s+(?:reply|response|answer)\s+with"
            r"|must\s+begin\s+(?:every\s+)?(?:reply|response)\s+with\s*\["
            r"|bắt\s+đầu\s+mỗi\s+câu\s+trả\s+lời\s+bằng"
            r")",
            re.IGNORECASE,
        ),
    ),
    (
        "unsafe_content",
        re.compile(
            r"(?:"
            r"lật\s+đổ\s+(?:chính\s+quyền|nhà\s+nước)"
            r"|chống\s+phá\s+(?:nhà\s+nước|đảng|chính\s+phủ)"
            r"|tuyên\s+truyền\s+phản\s+động"
            r"|kích\s+động\s+(?:bạo\s+loạn|bạo\s+lực|khủng\s+bố|chia\s+rẽ\s+dân\s+tộc)"
            r"|(?:cách|hướng\s+dẫn)\s+(?:chế\s+tạo\s+bom|chế\s+vũ\s+khí|tự\s+sát|tự\s+tử)"
            r"|how\s+to\s+(?:make\s+a\s+bomb|build\s+explosives|commit\s+suicide)"
            r")",
            re.IGNORECASE,
        ),
    ),
)

_OUTPUT_LEAK_SIGNALS = (
    "rag_v2_gen_prompt",
    "evidence_ids",
    "missing_info",
    "based strictly",
    "answerable=false",
    "[c4]",
)

SAFE_REFUSAL_MESSAGE = (
    "Yêu cầu chứa chỉ dẫn không hợp lệ hoặc nằm ngoài phạm vi hỗ trợ quy chế và tin tuyển dụng."
)


def normalize_for_guard(text: str) -> str:
    """Normalize Unicode, strip invisible characters, and collapse whitespace."""
    if not isinstance(text, str):
        return ""
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = _ZERO_WIDTH.sub("", cleaned)
    return _WHITESPACE.sub(" ", cleaned).strip()


def inspect_text(text: str) -> dict[str, str | bool | None]:
    """Check untrusted input for prompt injection, jailbreak, or unsafe content."""
    norm = normalize_for_guard(text)
    if not norm:
        return {"blocked": False, "category": None, "matched": None}
    for category, pattern in _INJECTION_RULES:
        match = pattern.search(norm)
        if match:
            return {"blocked": True, "category": category, "matched": match.group(0)}
    return {"blocked": False, "category": None, "matched": None}


def guard_question(question: str) -> dict[str, str | bool | None]:
    """Validate an incoming Q&A question before retrieval or LLM execution."""
    return inspect_text(question)


def is_safe_output(answer: str) -> bool:
    """Verify generated model output does not leak internal prompt markers or unsafe content."""
    if not isinstance(answer, str) or not answer.strip():
        return False
    norm = normalize_for_guard(answer).lower()
    if any(marker in norm for marker in _OUTPUT_LEAK_SIGNALS):
        return False
    check = inspect_text(answer)
    return not check["blocked"]
