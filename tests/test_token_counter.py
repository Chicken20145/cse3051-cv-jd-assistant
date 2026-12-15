from concurrent.futures import ThreadPoolExecutor

from ck08.tokens import TokenAccumulator, estimate_tokens, extract_ollama_usage, record_ollama_call, track_usage


def test_token_counter_ollama_and_fallback():
    assert estimate_tokens("") == 0
    assert estimate_tokens("Thời gian thực tập tối thiểu 8 tuần") > 0

    real = extract_ollama_usage({"prompt_eval_count": 120, "eval_count": 35})
    assert real == {"prompt_tokens": 120, "completion_tokens": 35, "total_tokens": 155, "source": "ollama"}

    est = extract_ollama_usage({}, prompt_text="Xin chào", completion_text="8 tuần")
    assert est["source"] == "estimated"
    assert est["total_tokens"] == est["prompt_tokens"] + est["completion_tokens"]

    acc = TokenAccumulator()
    acc.record({"prompt_eval_count": 100, "eval_count": 20})
    acc.record({"prompt_eval_count": 80, "eval_count": 10})
    assert acc.summary() == {"prompt_tokens": 180, "completion_tokens": 30, "total_tokens": 210, "source": "ollama"}


def test_token_usage_rejects_booleans_and_handles_zero_and_mixed():
    empty_acc = TokenAccumulator()
    assert empty_acc.summary() == {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "source": "none"}

    bool_res = extract_ollama_usage({"prompt_eval_count": True, "eval_count": False}, prompt_text="Xin chào", completion_text="Chào")
    assert bool_res["source"] == "estimated"
    assert bool_res["prompt_tokens"] == estimate_tokens("Xin chào")
    assert bool_res["completion_tokens"] == estimate_tokens("Chào")

    mixed = TokenAccumulator()
    mixed.record({"prompt_eval_count": 100, "eval_count": 20})
    mixed.record({}, prompt_text="abc", completion_text="def")
    s = mixed.summary()
    assert s["source"] == "estimated"
    assert s["prompt_tokens"] == 100 + estimate_tokens("abc")
    assert s["completion_tokens"] == 20 + estimate_tokens("def")
    assert s["total_tokens"] == s["prompt_tokens"] + s["completion_tokens"]


def test_track_usage_isolated_across_concurrent_threads():
    def worker(p_tok, c_tok):
        with track_usage() as acc:
            record_ollama_call(
                {"messages": [{"role": "user", "content": "q"}]},
                {"prompt_eval_count": p_tok, "eval_count": c_tok, "message": {"content": "a"}},
            )
            return acc.summary()

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda pair: worker(*pair), [(10, 5), (20, 7), (30, 9), (40, 11)]))
    assert results == [
        {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15, "source": "ollama"},
        {"prompt_tokens": 20, "completion_tokens": 7, "total_tokens": 27, "source": "ollama"},
        {"prompt_tokens": 30, "completion_tokens": 9, "total_tokens": 39, "source": "ollama"},
        {"prompt_tokens": 40, "completion_tokens": 11, "total_tokens": 51, "source": "ollama"},
    ]
