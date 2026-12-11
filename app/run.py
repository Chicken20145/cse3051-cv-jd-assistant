"""Start the local portal cleanly, or opt into synthetic demo seeding with --demo."""
import argparse
from functools import partial
from pathlib import Path

from app.db import initialize
from app.seed import seed_demo


def _load_m9(model_path: str):
    from ck08.m9 import load_m9_vi
    screener = load_m9_vi(Path(model_path))
    if screener._score is None:
        raise RuntimeError("M9 screening model unavailable: verify SHA-256 and scikit-learn==1.9.1")
    return screener


def main():
    parser = argparse.ArgumentParser(description="CSE3051 local portal launcher")
    parser.add_argument("--database", default="var/portal.sqlite3")
    parser.add_argument("--credentials", default="var/demo-credentials.json")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--threshold", type=float, default=0.65, help="Cosine similarity threshold for recommendations")
    parser.add_argument("--explain-model", default=None, help="Optional local Ollama model for explanations")
    parser.add_argument("--local-ai", action="store_true", help="Enable local Ollama AI for Q&A and evaluations")
    parser.add_argument("--m9-model", default=None, help="Optional path to trained M9 model.joblib for job screening")
    parser.add_argument("--lora-adapter", help="Verified local B adapter directory (requires --reranker-base)")
    parser.add_argument("--reranker-base", help="Local BAAI/bge-reranker-v2-m3 weights; no automatic download")
    parser.add_argument("--demo", action="store_true", help="Seed synthetic demo accounts, documents, and jobs")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if not -1 <= args.threshold <= 1:
        parser.error("--threshold must be between -1 and 1")
    if bool(args.lora_adapter) != bool(args.reranker_base):
        parser.error("--lora-adapter and --reranker-base must be supplied together")
    if args.demo:
        seed_demo(args.database, args.credentials)
        print("Demo prepared. Credentials file: " + args.credentials)
    else:
        initialize(args.database)
        print("Database initialized: " + args.database)
    if not args.prepare_only:
        import uvicorn
        if args.explain_model:
            import ck08.recommend as rec_mod
            import ck08.scoring as score_mod
            score_mod.MODEL = rec_mod.MODEL = args.explain_model
        ai = None
        if args.local_ai:
            from app.local_ai import LocalOllamaAI
            ai = LocalOllamaAI(chat_model=args.explain_model or "qwen3.5:9b", rag_version="v2")
        screening, screening_threshold = None, None
        if args.m9_model:
            pilot = _load_m9(args.m9_model)
            screening, screening_threshold = pilot.screen, pilot.threshold
            print(f"M9 screening enabled (threshold={screening_threshold:.6f})")
        from ck08.recommend import recommend
        recommender = recommend
        if args.lora_adapter:
            from ck08.rerank import load_lora_scorer, rerank_recommendations
            scorer = load_lora_scorer(args.lora_adapter, args.reranker_base)
            recommender = partial(rerank_recommendations, score_pairs=scorer)
        from app.main import create_app
        uvicorn.run(
            create_app(
                args.database,
                ai=ai,
                recommender=recommender,
                recommendation_reranked=bool(args.lora_adapter),
                recommendation_threshold=args.threshold,
                screening=screening,
                screening_threshold=screening_threshold,
            ),
            host="127.0.0.1",
            port=args.port,
        )


if __name__ == "__main__":
    main()
