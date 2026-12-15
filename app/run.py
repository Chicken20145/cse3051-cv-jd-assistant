"""Start the local portal cleanly, or opt into synthetic demo seeding with --demo."""
import hashlib
import argparse
from pathlib import Path

from ck08 import m9 as m9_mod
from app.db import initialize
from app.seed import seed_demo


def _load_m9(model_path: str, threshold: float | None = None):
    path = Path(model_path)
    if not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest == m9_mod.VI_MODEL_SHA256:
        screener = m9_mod.load_m9_vi(path, threshold=threshold)
    elif digest == m9_mod.MODEL_SHA256:
        screener = m9_mod.load_m9_pilot(path, threshold=threshold)
    else:
        return None
    return screener if screener._score is not None else None


def main():
    parser = argparse.ArgumentParser(description="CSE3051 local portal launcher")
    parser.add_argument("--database", default="var/portal.sqlite3")
    parser.add_argument("--credentials", default="var/demo-credentials.json")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--threshold", type=float, default=0.70, help="Cosine similarity threshold for recommendations")
    parser.add_argument("--explain-model", default=None, help="Optional local Ollama model for explanations")
    parser.add_argument("--local-ai", action="store_true", help="Enable local Ollama AI for Q&A and evaluations")
    parser.add_argument("--m9-model", default=None, help="Optional path to trained M9 model.joblib for job screening")
    parser.add_argument("--m9-threshold", type=float, default=None, help="Optional override threshold for M9 screener")
    parser.add_argument("--demo", action="store_true", help="Seed synthetic demo accounts, documents, and jobs")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if args.demo:
        seed_demo(args.database, args.credentials)
        print("Demo prepared. Credentials file: " + args.credentials)
    else:
        initialize(args.database)
        print("Database initialized: " + args.database)
    if not args.prepare_only:
        import uvicorn
        if args.explain_model:
            import ck08.rag as rag_mod
            import ck08.recommend as rec_mod
            import ck08.scoring as score_mod
            rag_mod.MODEL = score_mod.MODEL = rec_mod.MODEL = args.explain_model
        ai = None
        if args.local_ai:
            from app.local_ai import LocalOllamaAI
            ai = LocalOllamaAI(chat_model=args.explain_model or "qwen3.5:9b", rag_threshold=0.50)
        screening, screening_threshold = None, None
        if args.m9_model:
            try:
                pilot = _load_m9(args.m9_model, threshold=args.m9_threshold)
                if pilot is not None:
                    screening, screening_threshold = pilot.screen, pilot.threshold
                    print(f"M9 screening enabled (threshold={screening_threshold:.6f})")
            except Exception as exc:
                print(f"M9 screening unavailable ({exc}); continuing without screener")
        from app.main import create_app
        uvicorn.run(
            create_app(
                args.database,
                ai=ai,
                recommendation_threshold=args.threshold,
                screening=screening,
                screening_threshold=screening_threshold,
            ),
            host="127.0.0.1",
            port=args.port,
        )


if __name__ == "__main__":
    main()
