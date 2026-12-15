"""Import only verified model files from B's final delivery into the model directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def import_artifacts(source, destination=None):
    source = Path(source).resolve()
    destination = Path(destination or ROOT / "models/ck08-20261210").resolve()
    manifest = json.loads((ROOT / "ck08/b_artifacts.json").read_text(encoding="utf-8"))
    planned = [(source / "04_M9_Sang_loc_Lua_dao" / manifest["m9"]["file"],
                destination / manifest["m9"]["file"], manifest["m9"]["sha256"])]
    for name, digest in manifest["lora"]["files"].items():
        planned.append((source / "03_Top5_Goi_y_Viec_lam/bge_reranker_v2_m3_lora" / name,
                        destination / "bge_reranker_v2_m3_lora" / name, digest))
    # Verify everything before writing anything, including any existing destination.
    for src, dst, digest in planned:
        if hashlib.sha256(src.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unverified artifact: {src.name}")
        if dst.exists() and hashlib.sha256(dst.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Refusing to replace a different artifact: {dst.name}")
    for src, dst, _ in planned:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    return {"files": len(planned), "destination": str(destination), "verified": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="CK08_Vai_B_Final_Clean_2026-12-10 directory")
    args = parser.parse_args()
    print(json.dumps(import_artifacts(args.source)))
