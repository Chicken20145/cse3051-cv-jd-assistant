import pytest

from app.local_ai import EVAL_PROMPT, RAG_PROMPT as LOCAL_RAG_PROMPT
from ck08.prompt_loader import list_prompts, load_prompt
from ck08.rag import PROMPT as RAG_PROMPT, RAG_V2_GEN_PROMPT, RAG_V2_VERIFY_PROMPT
from ck08.recommend import EXPLANATION_CHECK_PROMPT, EXPLANATION_PROMPT
from ck08.scoring import SYSTEM as SCORING_SYSTEM


def test_all_prompts_extracted_to_markdown():
    prompts = list_prompts()
    expected = {
        "rag_select",
        "rag_v1_select",
        "rag_v2_generate",
        "rag_v2_verify",
        "recommend_explain",
        "recommend_check",
        "scoring_rubric",
        "eval_portal",
    }
    assert expected.issubset(prompts.keys())
    assert RAG_PROMPT == load_prompt("rag_select")
    assert LOCAL_RAG_PROMPT == load_prompt("rag_v1_select")
    assert RAG_V2_GEN_PROMPT == load_prompt("rag_v2_generate")
    assert RAG_V2_VERIFY_PROMPT == load_prompt("rag_v2_verify")
    assert EXPLANATION_PROMPT == load_prompt("recommend_explain")
    assert EXPLANATION_CHECK_PROMPT == load_prompt("recommend_check")
    assert SCORING_SYSTEM == load_prompt("scoring_rubric")
    assert EVAL_PROMPT == load_prompt("eval_portal")
    with pytest.raises(ValueError):
        load_prompt("../secret")
    with pytest.raises(FileNotFoundError):
        load_prompt("nonexistent_prompt_xyz")
