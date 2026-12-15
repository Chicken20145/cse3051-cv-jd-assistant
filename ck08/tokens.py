"""Token estimation and Ollama token-usage accounting for CK08."""

import math


def estimate_tokens(text: str) -> int:
    """Estimate multilingual (Vietnamese/English) token count deterministically."""
    if not isinstance(text, str) or not text:
        return 0
    utf8_len = len(text.encode("utf-8"))
    return max(1, math.ceil(utf8_len / 3.2))


def extract_ollama_usage(
    response: dict | None,
    prompt_text: str = "",
    completion_text: str = "",
) -> dict[str, int | str]:
    """Extract prompt/completion token counts from an Ollama response, or estimate."""
    if isinstance(response, dict):
        p_cnt = response.get("prompt_eval_count")
        c_cnt = response.get("eval_count")
        if type(p_cnt) is int and p_cnt >= 0 and type(c_cnt) is int and c_cnt >= 0:
            return {
                "prompt_tokens": p_cnt,
                "completion_tokens": c_cnt,
                "total_tokens": p_cnt + c_cnt,
                "source": "ollama",
            }
    p_est = estimate_tokens(prompt_text)
    c_est = estimate_tokens(completion_text)
    return {
        "prompt_tokens": p_est,
        "completion_tokens": c_est,
        "total_tokens": p_est + c_est,
        "source": "estimated",
    }


class TokenAccumulator:
    """Accumulate token usage across multi-step LLM workflows (e.g., 2-pass RAG)."""

    def __init__(self) -> None:
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.calls = 0
        self.all_ollama = True

    def record(
        self,
        response: dict | None = None,
        prompt_text: str = "",
        completion_text: str = "",
    ) -> dict[str, int | str]:
        usage = extract_ollama_usage(response, prompt_text=prompt_text, completion_text=completion_text)
        self.prompt_tokens += int(usage["prompt_tokens"])
        self.completion_tokens += int(usage["completion_tokens"])
        self.calls += 1
        if usage["source"] != "ollama":
            self.all_ollama = False
        return usage

    def summary(self) -> dict[str, int | str]:
        if self.calls == 0:
            return {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "source": "none",
            }
        source = "ollama" if self.all_ollama else "estimated"
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens,
            "source": source,
        }


import contextlib
import contextvars

_ACTIVE: contextvars.ContextVar["TokenAccumulator | None"] = contextvars.ContextVar("ck08_token_tracker", default=None)


@contextlib.contextmanager
def track_usage():
    """Collect token usage of every call_ollama() made inside the with-block."""
    acc = TokenAccumulator()
    token = _ACTIVE.set(acc)
    try:
        yield acc
    finally:
        _ACTIVE.reset(token)


def record_ollama_call(payload, response) -> None:
    """Called by ck08.scoring.call_ollama; no-op outside track_usage()."""
    acc = _ACTIVE.get()
    if acc is None:
        return
    messages = payload.get("messages") or [] if isinstance(payload, dict) else []
    prompt_text = "\n".join(str(m.get("content", "")) for m in messages if isinstance(m, dict))
    completion = ((response or {}).get("message") or {}).get("content", "") if isinstance(response, dict) else ""
    acc.record(response, prompt_text=prompt_text, completion_text=completion)
