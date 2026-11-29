"""Prepare a private local demo and start it without shell helpers."""
import argparse

from app.seed import seed_demo


def main():
    parser = argparse.ArgumentParser(description="CSE3051 local demo; synthetic data only")
    parser.add_argument("--database", default="var/demo.sqlite3")
    parser.add_argument("--credentials", default="var/demo-credentials.json")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--with-ollama", action="store_true", help="Enable local CV evaluation and document answers")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    seed_demo(args.database, args.credentials)
    print("Demo prepared. Credentials file: " + args.credentials)
    if not args.prepare_only:
        import uvicorn
        from app.main import create_app
        from app import local_ai
        uvicorn.run(create_app(args.database, ai=local_ai if args.with_ollama else None),
                    host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
