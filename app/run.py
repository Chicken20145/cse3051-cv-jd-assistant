"""Start the local portal cleanly, or opt into synthetic demo seeding with --demo."""
import argparse
import importlib.util
import sys
from pathlib import Path

from app.db import initialize
from app.seed import seed_demo


def _load_m9(model_path: str):
    path = Path(model_path)
    if not path.is_file():
        return None
    for candidate in (path.parents[2] / "ck08" / "m9.py", Path(r"D:\Zalo\Train AI\ck08\m9.py")):
        if candidate.is_file():
            venv_site = path.parent / ".venv" / "Lib" / "site-packages"
            if venv_site.is_dir() and str(venv_site) not in sys.path:
                sys.path.append(str(venv_site))
            spec = importlib.util.spec_from_file_location("ck08_external_m9", candidate)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["ck08_external_m9"] = mod
            spec.loader.exec_module(mod)
            pilot = mod.load_m9_pilot(path)
            return pilot if pilot._score is not None else None
    return None


def main():
    parser = argparse.ArgumentParser(description="CSE3051 local portal launcher")
    parser.add_argument("--database", default="var/portal.sqlite3")
    parser.add_argument("--credentials", default="var/demo-credentials.json")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--threshold", type=float, default=0.70, help="Cosine similarity threshold for recommendations")
    parser.add_argument("--explain-model", default=None, help="Optional local Ollama model for explanations")
    parser.add_argument("--local-ai", action="store_true", help="Enable local Ollama AI for Q&A and evaluations")
    parser.add_argument("--m9-model", default=None, help="Optional path to trained M9 model.joblib for job screening")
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
            import ck08.recommend as rec_mod
            import ck08.scoring as score_mod
            score_mod.MODEL = rec_mod.MODEL = args.explain_model
        ai = None
        if args.local_ai:
            from app.local_ai import LocalOllamaAI
            ai = LocalOllamaAI(chat_model=args.explain_model or "qwen2.5:3b")
        screening, screening_threshold = None, None
        if args.m9_model:
            try:
                pilot = _load_m9(args.m9_model)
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
